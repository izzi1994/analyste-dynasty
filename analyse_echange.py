"""Analyse une proposition d'échange pour izzi et donne un verdict : accepter, refuser ou contre-offre (US-17).

Utilisation :
    python analyse_echange.py --donne "CeeDee Lamb" --recoit "C.J. Stroud"
    python analyse_echange.py --donne "Tyler Warren,Antonio Williams" --recoit "Cam Ward"
    python analyse_echange.py --donne "2028 R1 izzi" --recoit "Jonah Coleman"

Joueurs : nom complet ou partie unique du nom (« Stroud »), séparés par des virgules.
Choix de repêchage : « AAAA Rn Équipe d'origine » (« 2028 R1 Faufileux ») ou le libellé exact (« 2028 R1.04 »).

La valeur de chaque côté part de la valeur dynasty US-11, puis subit trois ajustements :

1. Statut d'izzi (US-08). La valeur d'un joueur est coupée en une part immédiate (la saison qui vient) et une
   part future (les suivantes), selon la courbe d'âge d'US-11. Chaque part est pondérée selon le statut :
   un contender privilégie le présent, une équipe en reconstruction l'avenir et les choix de repêchage.
2. Consolidation. Dans chaque côté, les actifs sont triés par valeur et pondérés 1 / 0,8 / 0,6 / 0,4… :
   deux joueurs moyens valent moins qu'un très bon (cases de titulaires et places de roster limitées).
3. Alignement. Le meilleur alignement d'izzi (cases de la ligue, points par match projetés en 2027) est
   calculé avant et après l'échange ; la différence de points sur une saison (× 17) est ajoutée au côté
   qui en profite, pondérée selon le statut.

Verdict : r = valeur ajustée reçue / valeur ajustée donnée. r ≥ 1,05 : accepter ; 0,90 ≤ r < 1,05 : contre-offre
(avec l'actif du partenaire qui comble l'écart) ; r < 0,90 : refuser. Garde-fou : un contender ne gagne jamais
un échange qui fait baisser son alignement de plus de 1,5 pt par semaine (verdict « contre-offre » au mieux).

Les réglages sont des choix raisonnables, pas des valeurs mesurées : ils sont en constantes ci-dessous.

Sources : data/processed/valeur_ligue.csv (valeur_dynasty.ipynb), data/processed/valeur_choix.csv
(valeur_choix.ipynb), data/clean/*.parquet (collecte.py, nettoyage.py).
"""

import argparse
import re
import sys
import unicodedata

import numpy as np
import pandas as pd

from rapport import MOI, charger, statut_equipes

# --- Réglages -------------------------------------------------------------------------------------------------
# Poids selon le statut US-08 d'izzi : (part immédiate, part future, choix de repêchage), puis alignement.
POIDS_STATUT = {
    "contender à fenêtre courte": (1.5, 0.9, 0.8),
    "contender durable": (1.25, 1.0, 0.9),
    "reconstruction engagée": (0.9, 1.1, 1.15),
    "reconstruction à lancer": (0.75, 1.2, 1.25),
}
POIDS_ALIGNEMENT = {"contender à fenêtre courte": 1.0, "contender durable": 1.0,
                    "reconstruction engagée": 0.5, "reconstruction à lancer": 0.3}
CONSOLIDATION = [1.0, 0.8, 0.6, 0.4]     # 1er, 2e, 3e actif d'un côté, puis 0,4 pour les suivants
SEUIL_ACCEPTER, SEUIL_REFUSER = 1.05, 0.90
GARDE_FOU_CONTENDER = -1.5               # pts par semaine d'alignement perdus au plus pour un contender
MATCHS_SAISON = 17

# Courbe d'âge calée dans valeur_dynasty.ipynb (US-11) au 9/12/2026 : (âge de début du déclin, durée du déclin).
# Le script vérifie qu'elle redonne les années pondérées de valeur_ligue.csv ; sinon, il faut la mettre à jour.
COURBE_AGE = {"QB": (38, 7), "RB": (24, 9), "WR": (28, 6), "TE": (28, 5)}
DECOTE, HORIZON = 0.85, 12
PART_IMMEDIATE_SANS_AGE = 0.15           # recrue sans âge connu : surtout de la valeur future


def normaliser(texte):
    texte = unicodedata.normalize("NFKD", str(texte)).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9 ]", "", texte.lower()).strip()


# ---------------------------------------------------------------------------------------------------------------
# Les données
# ---------------------------------------------------------------------------------------------------------------

def production_conservee(age_saison, position):
    """Part de la production conservée pour chacune des HORIZON saisons à venir (1 avant le déclin)."""
    debut, duree = COURBE_AGE[position]
    a = age_saison + np.arange(HORIZON)
    return np.clip(1 - (a - debut) / duree, 0, 1)


def part_immediate(joueur):
    """Part de la valeur qui tient à la saison qui vient : 1ʳᵉ année / somme des années pondérées."""
    if pd.isna(joueur["age"]) or joueur["position"] not in COURBE_AGE:
        return PART_IMMEDIATE_SANS_AGE
    poids = DECOTE ** np.arange(HORIZON) * production_conservee(joueur["age"] + 1, joueur["position"])
    return float(poids[0] / poids.sum()) if poids.sum() > 0 else 1.0


def verifier_courbe(valeurs):
    v = valeurs.dropna(subset=["annees_ponderees", "age"])
    v = v[v["position"].isin(COURBE_AGE)]
    recalcul = v.apply(lambda j: (DECOTE ** np.arange(HORIZON) * production_conservee(j["age"] + 1, j["position"])).sum(),
                       axis=1)
    ecart = (recalcul - v["annees_ponderees"]).abs().max()
    if ecart > 0.02:
        print(f"Attention : COURBE_AGE ne redonne plus les années pondérées de valeur_ligue.csv (écart {ecart:.2f}). "
              "Recopie la courbe calée dans valeur_dynasty.ipynb.", file=sys.stderr)


def charger_tout():
    d = charger()
    e = statut_equipes(d)
    valeurs = d["valeurs"].copy()
    valeurs["equipe"] = valeurs["roster_id"].map(e.set_index("roster_id")["equipe"])
    choix = d["choix"].copy()
    verifier_courbe(valeurs)
    reglages = d["ligue"].iloc[0]
    cases = [c for c in reglages["roster_positions"].split(";") if c != "BN"]
    semaines = int(d["points_semaines"]["semaine"].max())
    ferme = semaines >= int(reglages["settings.trade_deadline"])
    return e, valeurs, choix, cases, ferme


# ---------------------------------------------------------------------------------------------------------------
# Les actifs échangés
# ---------------------------------------------------------------------------------------------------------------

def trouver_equipe(texte, e):
    n = normaliser(texte)
    trouvees = [r for _, r in e.iterrows()
                if n in (normaliser(r["team_name"]), normaliser(r["display_name"]), normaliser(r["equipe"]))]
    return trouvees[0] if len(trouvees) == 1 else None


def trouver_actif(texte, e, valeurs, choix):
    """Un joueur (ligne de valeur_ligue) ou un choix de repêchage (ligne de valeur_choix)."""
    texte = texte.strip()
    m = re.fullmatch(r"(\d{4})\s+R(\d)(?:\.(\d{1,2}))?\s*(.*)", texte, flags=re.I)
    if m:
        saison, ronde, rang, origine = int(m.group(1)), int(m.group(2)), m.group(3), m.group(4)
        c = choix[(choix["saison"] == saison) & (choix["ronde"] == ronde)]
        if rang:
            c = c[c["rang_dans_ronde"] == int(rang)]
        if origine:
            eq = trouver_equipe(origine, e)
            if eq is None:
                sys.exit(f"Équipe d'origine inconnue pour le choix « {texte} ».")
            c = c[c["origine"] == eq["roster_id"]]
        if len(c) != 1:
            sys.exit(f"Choix « {texte} » introuvable ou ambigu : précise « AAAA Rn Équipe » ou « AAAA Rn.rang ».")
        c = c.iloc[0]
        return dict(genre="choix", nom=f"{c['libelle']} (de {c['equipe_origine'].split(' (')[0]})", valeur=c["valeur"],
                    proprietaire=c["equipe_proprietaire"], cle=("choix", c["saison"], c["ronde"], c["origine"]))
    n = normaliser(texte)
    exacts = valeurs[valeurs["nom"].map(normaliser) == n]
    trouves = exacts if len(exacts) else valeurs[valeurs["nom"].map(normaliser).str.contains(n, regex=False)]
    if len(trouves) != 1:
        noms = ", ".join(trouves["nom"].head(6)) or "aucun"
        sys.exit(f"Joueur « {texte} » introuvable ou ambigu parmi les joueurs des rosters ({noms}).")
    j = trouves.iloc[0]
    valeur = 0.0 if pd.isna(j["valeur"]) else float(j["valeur"])
    return dict(genre="joueur", nom=j["nom"], valeur=valeur, proprietaire=j["equipe"], cle=("joueur", j["player_id"]),
                position=j["position"], age=j["age"], ppm=j["ppm_projete_2027"], rang=j["rang"],
                annees=j["annees_ponderees"], part_immediate=part_immediate(j))


# ---------------------------------------------------------------------------------------------------------------
# Les ajustements
# ---------------------------------------------------------------------------------------------------------------

def valeur_statut(actif, statut):
    immediat, futur, poids_choix = POIDS_STATUT[statut]
    if actif["genre"] == "choix":
        return actif["valeur"] * poids_choix
    p = actif["part_immediate"]
    return actif["valeur"] * (p * immediat + (1 - p) * futur)


def consolider(valeurs_ajustees):
    tries = sorted(valeurs_ajustees, reverse=True)
    poids = CONSOLIDATION + [CONSOLIDATION[-1]] * max(0, len(tries) - len(CONSOLIDATION))
    return sum(v * w for v, w in zip(tries, poids))


def meilleur_alignement(joueurs, cases):
    """Remplit les cases de la plus restrictive à la plus large avec les meilleurs points projetés.

    Les cases flexibles sont emboîtées (WRRB_FLEX ⊂ FLEX ⊂ SUPER_FLEX) : ce remplissage glouton est optimal.
    """
    eligibles = {"QB": {"QB"}, "RB": {"RB"}, "WR": {"WR"}, "TE": {"TE"}, "WRRB_FLEX": {"RB", "WR"},
                 "FLEX": {"RB", "WR", "TE"}, "SUPER_FLEX": {"QB", "RB", "WR", "TE"}}
    ordre = sorted(cases, key=lambda c: len(eligibles.get(c, set())))
    dispo = joueurs.dropna(subset=["ppm_projete_2027"]).sort_values("ppm_projete_2027", ascending=False)
    pris, alignement = set(), []
    for case in ordre:
        candidats = dispo[dispo["position"].isin(eligibles.get(case, set())) & ~dispo["player_id"].isin(pris)]
        if len(candidats):
            j = candidats.iloc[0]
            pris.add(j["player_id"])
            alignement.append((case, j["nom"], j["position"], float(j["ppm_projete_2027"])))
        else:
            alignement.append((case, "—", "", 0.0))
    return alignement


def analyser(donne, recoit, e, valeurs, choix, cases):
    moi = e[e["display_name"] == MOI].iloc[0]
    statut = moi["statut"]
    for a in donne:
        if a["proprietaire"] != moi["equipe"]:
            sys.exit(f"{a['nom']} n'appartient pas à izzi ({a['proprietaire']}).")
    partenaires = {a["proprietaire"] for a in recoit}
    if len(partenaires) != 1 or moi["equipe"] in partenaires:
        sys.exit("Ce qu'izzi reçoit doit venir d'une seule autre équipe : "
                 + ", ".join(f"{a['nom']} ({a['proprietaire']})" for a in recoit))
    partenaire = partenaires.pop()

    # Alignement avant / après.
    roster = valeurs[valeurs["equipe"] == moi["equipe"]]
    ids_donnes = {a["cle"][1] for a in donne if a["genre"] == "joueur"}
    ids_recus = {a["cle"][1] for a in recoit if a["genre"] == "joueur"}
    apres = pd.concat([roster[~roster["player_id"].isin(ids_donnes)], valeurs[valeurs["player_id"].isin(ids_recus)]])
    avant_al, apres_al = meilleur_alignement(roster, cases), meilleur_alignement(apres, cases)
    delta_semaine = sum(x[3] for x in apres_al) - sum(x[3] for x in avant_al)
    effet_alignement = delta_semaine * MATCHS_SAISON * POIDS_ALIGNEMENT[statut]

    cote = {}
    for nom, actifs in (("donne", donne), ("recoit", recoit)):
        base = sum(a["valeur"] for a in actifs)
        ajustees = [valeur_statut(a, statut) for a in actifs]
        cote[nom] = dict(base=base, statut=sum(ajustees), consolide=consolider(ajustees))
    G = cote["donne"]["consolide"] + max(0.0, -effet_alignement)
    R = cote["recoit"]["consolide"] + max(0.0, effet_alignement)
    r = R / G if G else float("inf")

    effets = {
        "base": cote["recoit"]["base"] - cote["donne"]["base"],
        "statut": (cote["recoit"]["statut"] - cote["recoit"]["base"]) - (cote["donne"]["statut"] - cote["donne"]["base"]),
        "consolidation": (cote["recoit"]["consolide"] - cote["recoit"]["statut"])
                         - (cote["donne"]["consolide"] - cote["donne"]["statut"]),
        "alignement": effet_alignement,
    }
    if r >= SEUIL_ACCEPTER:
        verdict = "ACCEPTER"
    elif r >= SEUIL_REFUSER:
        verdict = "CONTRE-OFFRE"
    else:
        verdict = "REFUSER"
    garde_fou = statut.startswith("contender") and delta_semaine < GARDE_FOU_CONTENDER and verdict == "ACCEPTER"
    if garde_fou:
        verdict = "CONTRE-OFFRE"
    return dict(moi=moi, statut=statut, partenaire=partenaire, donne=donne, recoit=recoit, cote=cote, G=G, R=R, r=r,
                effets=effets, delta_semaine=delta_semaine, avant_al=avant_al, apres_al=apres_al, verdict=verdict,
                garde_fou=garde_fou)


def contre_offre(res, e, valeurs, choix, cases):
    """L'actif du partenaire, hors échange, qui fait passer r au-dessus du seuil d'acceptation avec le moins de valeur."""
    deja = {a["cle"] for a in res["recoit"]}
    joueurs = valeurs[(valeurs["equipe"] == res["partenaire"]) & (valeurs["valeur"] > 0)]
    candidats = [trouver_actif(j["nom"], e, valeurs, choix) for _, j in joueurs.iterrows()]
    choix_partenaire = choix[choix["equipe_proprietaire"] == res["partenaire"]]
    candidats += [dict(genre="choix", nom=f"{c['libelle']} (de {c['equipe_origine'].split(' (')[0]})", valeur=c["valeur"],
                       proprietaire=c["equipe_proprietaire"], cle=("choix", c["saison"], c["ronde"], c["origine"]))
                  for _, c in choix_partenaire.iterrows()]
    suffisants = []
    for c in candidats:
        if c["cle"] in deja:
            continue
        essai = analyser(res["donne"], res["recoit"] + [c], e, valeurs, choix, cases)
        if essai["r"] >= SEUIL_ACCEPTER and not essai["garde_fou"]:
            suffisants.append((c["valeur"], c, essai))
    return min(suffisants, key=lambda x: x[0])[1:] if suffisants else None


# ---------------------------------------------------------------------------------------------------------------
# Affichage
# ---------------------------------------------------------------------------------------------------------------

def fr(x, d=1):
    return f"{x:,.{d}f}".replace(",", " ").replace(".", ",")


def signe(x, d=0):
    return ("+" if x >= 0 else "−") + fr(abs(x), d)


def decrire(a):
    if a["genre"] == "choix":
        return f"{a['nom']} : valeur {fr(a['valeur'])} (choix de repêchage)"
    age = "âge inconnu" if pd.isna(a["age"]) else f"{fr(a['age'])} ans"
    ppm = "sans projection" if pd.isna(a["ppm"]) else f"{fr(a['ppm'])} pts/match 2027"
    return (f"{a['nom']} ({a['position']}, {age}) : valeur {fr(a['valeur'])}, {a['rang']:.0f}ᵉ de la ligue, {ppm}, "
            f"part immédiate {a['part_immediate']:.0%}")


def raisons(res):
    eff, s = res["effets"], res["statut"]
    imm, fut, pc = POIDS_STATUT[s]
    textes = {}
    d, rc = res["cote"]["donne"], res["cote"]["recoit"]
    textes["base"] = (f"Valeur dynasty US-11 : izzi reçoit {fr(rc['base'])} et donne {fr(d['base'])} "
                      f"({signe(eff['base'])}).")
    jeunes = [a for a in res["recoit"] + res["donne"] if a["genre"] == "joueur"]
    detail = ", ".join(f"{a['nom']} {a['part_immediate']:.0%}" for a in jeunes)
    nb_choix = sum(a["genre"] == "choix" for a in res["recoit"] + res["donne"])
    textes["statut"] = (f"Statut « {s} » : la saison qui vient compte ×{fr(imm, 2)}, les suivantes ×{fr(fut, 2)}"
                        + (f", les choix ×{fr(pc, 2)}" if nb_choix else "")
                        + f" ({signe(eff['statut'])}). Part de la valeur dans la saison qui vient : {detail}.")
    nd, nr = len(res["donne"]), len(res["recoit"])
    textes["consolidation"] = (f"Consolidation : {nd} actif(s) donné(s) contre {nr} reçu(s) ; les actifs secondaires "
                               f"d'un côté sont décotés ({signe(eff['consolidation'])}). "
                               + ("Le meilleur actif est du côté d'izzi." if eff["consolidation"] > 0 else
                                  "Le meilleur actif part chez le partenaire." if eff["consolidation"] < 0 else ""))
    avant = {x[1]: x for x in res["avant_al"]}
    apres = {x[1]: x for x in res["apres_al"]}
    entrent = [f"{n} ({apres[n][2]}, {fr(apres[n][3])})" for n in apres if n not in avant and n != "—"]
    sortent = [f"{n} ({avant[n][2]}, {fr(avant[n][3])})" for n in avant if n not in apres and n != "—"]
    detail_al = (f"Entrent parmi les titulaires : {', '.join(entrent) or 'personne'} ; sortent : "
                 f"{', '.join(sortent) or 'personne'}")
    textes["alignement"] = (f"Alignement de départ : {signe(res['delta_semaine'], 1)} pts par semaine, soit "
                            f"{signe(res['delta_semaine'] * MATCHS_SAISON)} pts sur une saison "
                            f"(pondéré {signe(eff['alignement'])}). {detail_al}.")
    ordre = sorted(eff, key=lambda k: abs(eff[k]), reverse=True)[:3]
    return [textes[k] for k in ordre]


def afficher(res, contre, ferme):
    moi = res["moi"]
    print(f"\nAnalyse d'échange — {moi['equipe']} ({moi['bilan']}, {res['statut']}) avec {res['partenaire']}")
    if ferme:
        print("Rappel : la date limite des échanges est passée ; cette analyse vaut pour la réouverture.")
    for titre, actifs in (("izzi donne", res["donne"]), ("izzi reçoit", res["recoit"])):
        print(f"\n{titre} :")
        for a in actifs:
            print(f"  - {decrire(a)}")
    d, rc = res["cote"]["donne"], res["cote"]["recoit"]
    print(f"\n{'':<36}{'donne':>10}{'reçoit':>10}")
    print(f"{'1. valeur dynasty US-11':<36}{fr(d['base']):>10}{fr(rc['base']):>10}")
    print(f"{'2. ajustée selon le statut':<36}{fr(d['statut']):>10}{fr(rc['statut']):>10}")
    print(f"{'3. après consolidation':<36}{fr(d['consolide']):>10}{fr(rc['consolide']):>10}")
    al = res["effets"]["alignement"]
    print(f"{'4. impact sur l alignement':<36}{fr(max(0, -al)):>10}{fr(max(0, al)):>10}")
    print(f"{'Total ajusté':<36}{fr(res['G']):>10}{fr(res['R']):>10}")
    print(f"\nRapport reçu / donné : {fr(res['r'], 2)} (accepter ≥ {fr(SEUIL_ACCEPTER, 2)}, refuser < {fr(SEUIL_REFUSER, 2)})")
    print(f"\nVERDICT : {res['verdict']}")
    if res["garde_fou"]:
        print(f"  (garde-fou : l'alignement perd {fr(-res['delta_semaine'])} pts par semaine, plus que "
              f"{fr(-GARDE_FOU_CONTENDER)} pour un contender)")
    print("\nLes 3 raisons principales :")
    for k, t in enumerate(raisons(res), 1):
        print(f"  {k}. {t}")
    if res["verdict"] == "CONTRE-OFFRE":
        if contre:
            actif, essai = contre
            print(f"\nContre-offre : demander aussi {actif['nom']} (valeur {fr(actif['valeur'])}) ; "
                  f"le rapport passerait à {fr(essai['r'], 2)}.")
        else:
            print("\nContre-offre : aucun actif seul du partenaire ne suffit à combler l'écart ; retirer un actif donné.")


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--donne", required=True, help="joueurs ou choix donnés par izzi, séparés par des virgules")
    p.add_argument("--recoit", required=True, help="joueurs ou choix reçus, séparés par des virgules")
    args = p.parse_args()
    e, valeurs, choix, cases, ferme = charger_tout()
    donne = [trouver_actif(x, e, valeurs, choix) for x in args.donne.split(",") if x.strip()]
    recoit = [trouver_actif(x, e, valeurs, choix) for x in args.recoit.split(",") if x.strip()]
    res = analyser(donne, recoit, e, valeurs, choix, cases)
    contre = contre_offre(res, e, valeurs, choix, cases) if res["verdict"] == "CONTRE-OFFRE" else None
    afficher(res, contre, ferme)


if __name__ == "__main__":
    main()
