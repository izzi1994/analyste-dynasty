"""Alertes de ballottage : les agents libres de la ligue qui mériteraient une place chez izzi (US-18).

Utilisation :
    python alertes_ballottage.py              # seuil de valeur par défaut (40)
    python alertes_ballottage.py --seuil 0    # tout voir, pour calibrer le seuil
    python alertes_ballottage.py --heures 24  # popularité sur les dernières 24 h

Pour chaque agent libre (joueur actif de la base Sleeper, QB/RB/WR/TE, sur aucun roster de la ligue) :
- sa valeur dynasty US-11, calculée dans valeur_dynasty.ipynb (étape 8) → data/processed/valeur_agents_libres.csv ;
- sa popularité récente : nombre d'ajouts dans toutes les ligues Sleeper (endpoint /players/nfl/trending/add) ;
- l'effet de son arrivée sur le meilleur alignement d'izzi (même calcul qu'analyse_echange.py, US-17), en
  libérant le joueur du banc d'izzi qui a le moins de valeur.

Deux listes :
1. Alertes : valeur US-11 ≥ seuil (et > 0 : « --seuil 0 » liste tous les agents libres qui ont une valeur).
2. À surveiller : joueur tendance (dans les ajouts Sleeper) qui améliorerait l'alignement d'izzi.

Comment choisir le seuil (au 9/12/2026) :
- au-dessus de l'erreur du modèle : 2,4 pts/match d'erreur moyenne × 17 matchs × 0,5 (agent libre sans valeur
  marché) ≈ 20 ;
- 40 ≈ la valeur du 30 % supérieur des joueurs des rosters (70ᵉ centile : 39) ;
- viser 0 à 5 alertes par semaine ; une libération en dynasty se rattrape mal, mieux vaut un seuil un peu haut.

Résultat : alertes/alertes_AAAA-MM-JJ.md (et affiché à l'écran).
"""

import argparse
from datetime import date
from pathlib import Path

import pandas as pd

from analyse_echange import charger_tout, fr, meilleur_alignement
from collecte import API, get_json
from rapport import MOI

SEUIL_DEFAUT = 40           # valeur US-11 minimale pour une alerte
HEURES_DEFAUT = 72          # fenêtre de popularité Sleeper
NB_TENDANCE = 200           # nombre de joueurs tendance demandés à Sleeper
QB_MINIMUM = 3              # en Superflex, on ne libère pas un QB si izzi en a 3 ou moins
POSITIONS = ["QB", "RB", "WR", "TE"]
FICHIER_LIBRES = Path("data/processed/valeur_agents_libres.csv")
DOSSIER = Path("alertes")


def charger_libres():
    if not FICHIER_LIBRES.exists():
        raise SystemExit(f"{FICHIER_LIBRES} introuvable : exécute d'abord valeur_dynasty.ipynb (étape 8).")
    libres = pd.read_csv(FICHIER_LIBRES, dtype={"player_id": str})
    libres["valeur"] = libres["valeur"].fillna(0.0)
    libres["ecart_remplacant"] = libres["ppm_projete_2027"] - libres["ppm_remplacant"]
    libres["ppm_2026"] = libres["ppm_base"].where(libres["saison_base"] == 2026)
    return libres


def tendance(heures):
    """{player_id: (nombre d'ajouts, rang dans la liste Sleeper)} sur les `heures` dernières heures."""
    liste = get_json(f"{API}/players/nfl/trending/add?lookback_hours={heures}&limit={NB_TENDANCE}")
    return {x["player_id"]: (x["count"], rang) for rang, x in enumerate(liste, 1)}


def candidat_a_liberer(roster, arrivant):
    """Joueur du banc d'izzi avec la plus petite valeur, puis la plus petite projection ; garde QB_MINIMUM QB."""
    banc = roster[roster["statut"] == "banc"].copy()
    nb_qb = ((roster["position"] == "QB") & roster["statut"].isin(["titulaire", "banc"])).sum()
    if arrivant["position"] != "QB" and nb_qb <= QB_MINIMUM:
        banc = banc[banc["position"] != "QB"]
    banc["proj"] = banc["ppm_projete_2027"].fillna(-1)
    return banc.sort_values(["valeur", "proj"]).iloc[0] if len(banc) else None


def evaluer(joueur, roster, cases, avant_total):
    """Alignement après l'ajout du joueur et la libération du candidat ; libération recommandée ou non."""
    libere = candidat_a_liberer(roster, joueur)
    apres = roster if libere is None else roster[roster["player_id"] != libere["player_id"]]
    apres = pd.concat([apres, joueur.to_frame().T])
    apres["ppm_projete_2027"] = pd.to_numeric(apres["ppm_projete_2027"])
    alignement = meilleur_alignement(apres, cases)
    delta = sum(x[3] for x in alignement) - avant_total
    titulaire = next((case for case, nom, *_ in alignement if nom == joueur["nom"]), None)
    v_libere = 0.0 if libere is None else float(libere["valeur"])
    # Libération recommandée si l'agent libre vaut plus, ou autant mais avec un meilleur alignement.
    recommande = libere is not None and (joueur["valeur"] > v_libere or (joueur["valeur"] == v_libere and delta > 0))
    return dict(libere=libere, delta=delta, case=titulaire, recommande=recommande)


def ligne(j, ev, tend):
    ajouts = tend.get(j["player_id"])
    pop = f"{ajouts[0]:,} ajouts ({ajouts[1]}ᵉ)".replace(",", " ") if ajouts else "—"
    p26 = fr(j["ppm_2026"]) if pd.notna(j["ppm_2026"]) else "—"
    proj = fr(j["ppm_projete_2027"]) if pd.notna(j["ppm_projete_2027"]) else "—"
    ecart = f"{j['ecart_remplacant']:+.1f}".replace(".", ",").replace("-", "−") if pd.notna(j["ecart_remplacant"]) else "—"
    age = fr(j["age"]) if pd.notna(j["age"]) else "—"
    effet = (f"+{fr(ev['delta'])} pt/sem." + (f", titulaire en {ev['case']}" if ev["case"] else "")
             if ev["delta"] > 0.05 else "aucun (resterait sur le banc)")
    if ev["libere"] is None:
        liberer = "aucun joueur du banc libérable"
    else:
        l = ev["libere"]
        liberer = f"{l['nom']} ({l['position']}, valeur {fr(l['valeur'])})" + ("" if ev["recommande"] else " — non recommandé")
    return (f"| {j['nom']} | {j['position']} | {j['equipe_nfl'] if pd.notna(j['equipe_nfl']) else '—'} | {age} | {fr(j['valeur'])} | {p26} | {proj} "
            f"| {ecart} | {pop} | {effet} | {liberer} |")


ENTETE = ("| Joueur | Pos. | NFL | Âge | Valeur US-11 | Pts/match 2026 | Projeté 2027 | Écart au remplaçant | "
          "Popularité | Effet sur l'alignement | Joueur à libérer |\n|---|---|---|---|---|---|---|---|---|---|---|")


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--seuil", type=float, default=SEUIL_DEFAUT, help=f"valeur US-11 minimale (défaut {SEUIL_DEFAUT})")
    p.add_argument("--heures", type=int, default=HEURES_DEFAUT, help=f"fenêtre de popularité (défaut {HEURES_DEFAUT} h)")
    args = p.parse_args()

    e, valeurs, _, cases, _ = charger_tout()
    moi = e[e["display_name"] == MOI].iloc[0]
    roster = valeurs[valeurs["equipe"] == moi["equipe"]].copy()
    roster["valeur"] = roster["valeur"].fillna(0.0)
    libres = charger_libres()
    libres = libres[libres["position"].isin(POSITIONS)]
    tend = tendance(args.heures)
    avant_total = sum(x[3] for x in meilleur_alignement(roster, cases))

    evals = {j["player_id"]: evaluer(j, roster, cases, avant_total) for _, j in libres.iterrows()}
    libres = libres.assign(tendance=libres["player_id"].isin(tend.keys()),
                           delta=libres["player_id"].map(lambda pid: evals[pid]["delta"]))
    alertes = libres[(libres["valeur"] >= args.seuil) & (libres["valeur"] > 0)].sort_values("valeur", ascending=False)
    surveiller = libres[libres["tendance"] & (libres["delta"] > 0.05) & ~libres["player_id"].isin(alertes["player_id"])]
    surveiller = surveiller.sort_values("delta", ascending=False)
    tendance_libres = libres[libres["tendance"]].assign(rang_t=lambda d: d["player_id"].map(lambda x: tend[x][1]))
    proches = libres.sort_values(["valeur", "ecart_remplacant"], ascending=False).head(5)

    jour = date.today()
    nb_roster = int(roster["statut"].isin(["titulaire", "banc"]).sum())
    texte = [
        f"# Alertes de ballottage — {moi['equipe']} — {jour.strftime('%d/%m/%Y')}",
        "",
        f"- Agents libres évalués : {len(libres)} QB/RB/WR/TE ({(libres['valeur'] > 0).sum()} avec une valeur US-11 "
        f"positive). Seuil d'alerte : valeur ≥ {fr(args.seuil, 0)}.",
        f"- Popularité : ajouts dans toutes les ligues Sleeper sur {args.heures} h (les {NB_TENDANCE} joueurs les plus "
        f"ajoutés) ; {len(tendance_libres)} sont libres dans notre ligue. Ce signal vient surtout de ligues annuelles : "
        "il indique un besoin immédiat (blessure, remplaçant d'une semaine), pas une valeur dynasty.",
        f"- Effectif d'izzi : {nb_roster} joueurs hors IR et taxi ; chaque ajout oblige à libérer un joueur du banc "
        f"(le moins valorisé, au moins {QB_MINIMUM} QB gardés).",
        "- Effet sur l'alignement : meilleur alignement d'izzi (points par match projetés 2027), avant et après l'ajout "
        "et la libération.",
        "",
        f"## 1. Alertes (valeur ≥ {fr(args.seuil, 0)})",
        "",
    ]
    texte += [ENTETE] + [ligne(j, evals[j["player_id"]], tend) for _, j in alertes.iterrows()] if len(alertes) else [
        f"Aucun agent libre n'atteint le seuil. Le meilleur vaut {fr(libres['valeur'].max())} : par construction, les "
        "agents libres sont proches du niveau du remplaçant (la rareté est nulle sous ce niveau)."]
    texte += ["", "## 2. À surveiller (joueurs tendance qui amélioreraient l'alignement)", ""]
    texte += [ENTETE] + [ligne(j, evals[j["player_id"]], tend) for _, j in surveiller.iterrows()] if len(surveiller) else [
        "Aucun joueur tendance n'entrerait dans le meilleur alignement d'izzi."]
    texte += ["", "## 3. Les joueurs tendance libres dans la ligue", ""]
    texte += [ENTETE] + [ligne(j, evals[j["player_id"]], tend) for _, j in tendance_libres.sort_values("rang_t").iterrows()] \
        if len(tendance_libres) else ["Aucun joueur tendance n'est libre dans la ligue."]
    texte += ["", "## 4. Les 5 agents libres les plus proches du seuil", "",
              "Classés par valeur, puis par écart au remplaçant (points par match projetés en 2027 au-dessus du "
              "remplaçant de la position ; négatif = sous le remplaçant, donc valeur modèle nulle).", ""]
    texte += [ENTETE] + [ligne(j, evals[j["player_id"]], tend) for _, j in proches.iterrows()]
    texte += ["", "_Sources : data/processed/valeur_agents_libres.csv et valeur_ligue.csv (valeur_dynasty.ipynb), "
              f"API Sleeper /players/nfl/trending/add ({args.heures} h). Généré par alertes_ballottage.py (US-18)._", ""]

    DOSSIER.mkdir(exist_ok=True)
    chemin = DOSSIER / f"alertes_{jour.isoformat()}.md"
    chemin.write_text("\n".join(texte), encoding="utf-8")
    print("\n".join(texte))
    print(f"→ {chemin}")


if __name__ == "__main__":
    main()
