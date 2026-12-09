"""Rassemble les données utiles au rapport hebdomadaire d'izzi dans un fichier de contexte compact (US-12).

Sources (déjà produites par les US précédentes) :
    data/clean/*.parquet               ligue, équipes, rosters, alignements, points par semaine, transactions (US-05/06)
    data/processed/valeur_ligue.csv    valeur dynasty de tous les joueurs des rosters (US-11, valeur_dynasty.ipynb)
    data/processed/valeur_choix.csv    valeur des choix de repêchage futurs (US-13, valeur_choix.ipynb)
    data/players_nfl.json              base Sleeper (dates de naissance)

Le statut des équipes reprend la règle d'US-08 (statut_equipes.ipynb) : contender si les points de la saison
dépassent la médiane de la ligue, puis « durable / à fenêtre courte » ou « engagée / à lancer » selon que l'âge moyen
des titulaires est sous ou au-dessus de la médiane.

Utilisation :
    python rapport.py             écrit rapports/contexte_AAAA-MM-JJ.md
    python rapport.py --prompt    écrit le contexte, puis affiche le gabarit prompts/rapport_hebdo.md rempli
                                  (à copier dans un assistant pour rédiger rapports/rapport_AAAA-MM-JJ.md)
"""

import argparse
import json
from datetime import date
from pathlib import Path

import nflreadpy as nfl
import pandas as pd

RACINE = Path(__file__).parent
CLEAN = RACINE / "data" / "clean"
VALEURS = RACINE / "data" / "processed" / "valeur_ligue.csv"
CHOIX = RACINE / "data" / "processed" / "valeur_choix.csv"
BASE_JOUEURS = RACINE / "data" / "players_nfl.json"
GABARIT = RACINE / "prompts" / "rapport_hebdo.md"
DOSSIER_RAPPORTS = RACINE / "rapports"
MOI = "izzi"
POSITIONS = ["QB", "RB", "WR", "TE"]
SEMAINES_RECENTES = 3          # transactions et forme : les 3 dernières semaines jouées
NB_JOUEURS_PAR_EQUIPE = 5      # meilleurs joueurs montrés pour chaque autre équipe
NB_ECARTS = 10                 # plus grands écarts modèle / marché listés


def tableau(df, decimales=1):
    """DataFrame -> tableau Markdown compact (nombres arrondis, cases vides pour les valeurs manquantes)."""
    def cellule(x):
        if pd.isna(x):
            return "—"
        if isinstance(x, float):
            return f"{x:.0f}" if x.is_integer() and decimales == 0 else f"{x:.{decimales}f}"
        return str(x).replace("|", "/")
    lignes = ["| " + " | ".join(map(str, df.columns)) + " |", "|" + "---|" * len(df.columns)]
    lignes += ["| " + " | ".join(cellule(x) for x in ligne) + " |" for ligne in df.itertuples(index=False)]
    return "\n".join(lignes)


def charger():
    """Toutes les tables utiles, avec l'équipe fantasy de chaque roster."""
    d = {nom: pd.read_parquet(CLEAN / f"{nom}.parquet")
         for nom in ("ligue", "gerants", "rosters", "roster_joueurs", "points_semaines", "transactions")}
    equipes = d["rosters"].merge(d["gerants"][["user_id", "display_name", "team_name"]],
                                 left_on="owner_id", right_on="user_id")
    equipes["equipe"] = equipes["team_name"] + " (" + equipes["display_name"] + ")"
    d["equipes"] = equipes
    valeurs = pd.read_csv(VALEURS, dtype={"player_id": str})
    d["valeurs"] = valeurs.merge(d["roster_joueurs"][["player_id", "roster_id", "poste_alignement"]],
                                 on="player_id", how="left")
    d["base"] = json.loads(BASE_JOUEURS.read_text())
    d["choix"] = pd.read_csv(CHOIX)
    return d


def disponibilite(d, semaine):
    """Pour la semaine à venir : « bye » si l'équipe NFL ne joue pas, sinon le statut de blessure Sleeper (vide = OK)."""
    calendrier = nfl.load_schedules([nfl.get_current_season()]).to_pandas()
    matchs = calendrier[(calendrier["game_type"] == "REG") & (calendrier["week"] == semaine)]
    equipes_qui_jouent = set(matchs["home_team"]) | set(matchs["away_team"])
    toutes = set(calendrier.loc[calendrier["game_type"] == "REG", "home_team"])
    blessure = d["valeurs"]["player_id"].map(lambda pid: d["base"].get(pid, {}).get("injury_status"))
    bye = d["valeurs"]["equipe_nfl"].isin(toutes - equipes_qui_jouent)
    return pd.Series(blessure.where(~bye, "bye").fillna("").to_numpy(), index=d["valeurs"]["player_id"])


def statut_equipes(d):
    """Règle d'US-08, plus le classement de la ligue et la valeur dynasty de chaque roster par position."""
    par_semaine = d["points_semaines"].drop_duplicates(["semaine", "roster_id"])
    points = par_semaine.groupby("roster_id")["points_equipe"].sum().rename("points")

    roster = d["roster_joueurs"]
    titulaires = roster[roster["statut"] == "titulaire"].copy()
    naissance = pd.to_datetime(titulaires["player_id"].map(lambda pid: d["base"].get(pid, {}).get("birth_date")))
    titulaires["age"] = (pd.Timestamp.today().normalize() - naissance).dt.days / 365.25
    age = titulaires.groupby("roster_id")["age"].mean().rename("age_titulaires")

    e = d["equipes"].merge(points, on="roster_id").merge(age, on="roster_id")
    contender = e["points"] > e["points"].median()
    jeune = e["age_titulaires"] < e["age_titulaires"].median()
    e["statut"] = [("contender " + ("durable" if j else "à fenêtre courte")) if c
                   else ("reconstruction " + ("engagée" if j else "à lancer")) for c, j in zip(contender, jeune)]
    e["bilan"] = e["wins"].astype(str) + "-" + e["losses"].astype(str)
    e = e.sort_values(["wins", "points"], ascending=False).reset_index(drop=True)
    e["place"] = e.index + 1

    v = d["valeurs"]
    par_position = v.pivot_table(index="roster_id", columns="position", values="valeur", aggfunc="sum").fillna(0)
    e = e.merge(par_position[POSITIONS], left_on="roster_id", right_index=True, how="left")
    e["valeur_totale"] = e[POSITIONS].sum(axis=1)
    e["valeur_choix"] = e["roster_id"].map(d["choix"].groupby("proprietaire")["valeur"].sum()).fillna(0)
    for pos in POSITIONS + ["valeur_totale", "valeur_choix"]:
        e[f"rang_{pos}"] = e[pos].rank(ascending=False, method="min").astype(int)
    return e


def section_ligue(d, e, semaines):
    reglages = d["ligue"].iloc[0]
    cases = [c for c in reglages["roster_positions"].split(";") if c != "BN"]
    nb_playoffs = int(reglages["settings.playoff_teams"])
    debut_playoffs = int(reglages["settings.playoff_week_start"])
    date_limite = int(reglages["settings.trade_deadline"])
    v = d["valeurs"]
    remplacants = v.dropna(subset=["ppm_remplacant"]).groupby("position")["ppm_remplacant"].first()
    echanges = ("**fermés** : la date limite (semaine %d) est passée ; ils rouvrent après la finale" % date_limite
                if semaines >= date_limite else "ouverts jusqu'à la semaine %d" % date_limite)
    return f"""## Ligue

- {len(e)} équipes, Superflex, barème PPR ; titulaires : {", ".join(cases)}.
- Semaines jouées : {semaines} ; playoffs : {nb_playoffs} équipes à partir de la semaine {debut_playoffs}.
- Échanges {echanges}.
- Valeur dynasty (US-11) : valeur finale = ALPHA × valeur modèle + (1 − ALPHA) × valeur marché, ALPHA = {v["alpha"].iloc[0]:g}.
  Rangs calculés parmi les {len(v)} joueurs des rosters. Valeur marché : consensus dynasty Superflex de FantasyPros.
- Joueur de remplacement (pts/match projetés 2027) : {", ".join(f"{p} {remplacants[p]:.2f}" for p in POSITIONS)}.
  Valeur modèle = (pts/match projetés − remplaçant) × 17 × années pondérées ; années pondérées = saisons productives
  restantes selon la courbe d'âge, chaque année comptant 85 % de la précédente.
"""


def section_statuts(e):
    t = e.assign(**{"équipe": e["equipe"]})[
        ["place", "équipe", "bilan", "points", "age_titulaires", "statut", "valeur_totale", "rang_valeur_totale",
         "valeur_choix", "rang_valeur_choix", "rang_QB", "rang_RB", "rang_WR", "rang_TE"]].rename(columns={
            "age_titulaires": "âge titulaires", "valeur_totale": "valeur roster", "rang_valeur_totale": "rang valeur",
            "valeur_choix": "valeur choix", "rang_valeur_choix": "rang choix",
            "rang_QB": "rang QB", "rang_RB": "rang RB", "rang_WR": "rang WR", "rang_TE": "rang TE"})
    return ("## Statut des équipes (règle US-08) et valeur dynasty des rosters\n\n"
            "Place : classement par victoires puis points. Rang QB/RB/WR/TE : rang de la valeur dynasty totale du "
            "roster à cette position (1 = la plus forte).\n\n" + tableau(t, 1))


COLONNES_JOUEUR = {"rang": "rang", "nom": "joueur", "position": "pos", "age": "âge", "valeur": "valeur",
                   "valeur_modele": "val. modèle", "valeur_marche": "val. marché",
                   "rang_modele": "rang modèle", "rang_marche": "rang marché",
                   "ppm_projete_2027": "pts/match 2027", "ppm_base": "pts/match saison", "matchs_base": "matchs",
                   "annees_ponderees": "années pondérées"}


ENTIERS = ["rang", "rang_modele", "rang_marche", "matchs_base", "écart"]


def joueurs(df, colonnes=COLONNES_JOUEUR):
    """Colonnes choisies d'une table de joueurs, rangs et matchs en entiers, renommées pour le contexte."""
    d = df[list(colonnes)].copy()
    for c in ENTIERS:
        if c in d:
            d[c] = d[c].round().astype("Int64")
    if "annees_ponderees" in d:                # 2 décimales : 2.47, pas 2.5
        d["annees_ponderees"] = d["annees_ponderees"].map(lambda x: "—" if pd.isna(x) else f"{x:.2f}")
    return d.rename(columns=colonnes)


def section_izzi(d, e):
    moi = e[e["display_name"] == MOI].iloc[0]
    v = d["valeurs"][d["valeurs"]["roster_id"] == moi["roster_id"]].sort_values("rang")
    recentes = d["points_semaines"]
    derniere = recentes["semaine"].max()
    forme = (recentes[(recentes["roster_id"] == moi["roster_id"])
                      & (recentes["semaine"] > derniere - SEMAINES_RECENTES)]
             .groupby("player_id")["points"].mean().rename(f"pts moy. {SEMAINES_RECENTES} dern. sem."))
    dispo = disponibilite(d, derniere + 1)
    v = v.assign(dispo=v["player_id"].map(dispo))
    alignement = (v[v["poste_alignement"].notna()].merge(forme, left_on="player_id", right_index=True, how="left")
                  .assign(case=lambda x: x["poste_alignement"]))
    colonnes_alignement = {"case": "case", **COLONNES_JOUEUR,
                           "dispo": f"dispo S{derniere + 1}",
                           f"pts moy. {SEMAINES_RECENTES} dern. sem.": f"pts moy. {SEMAINES_RECENTES} dern. sem."}
    ordre = {c: i for i, c in enumerate(["QB", "RB", "WR", "TE", "FLEX", "WRRB_FLEX", "SUPER_FLEX"])}
    alignement = alignement.sort_values("case", key=lambda s: s.map(ordre))
    rangs = ", ".join(f"{p} {moi[f'rang_{p}']}ᵉ" for p in POSITIONS)
    reste = v[v["poste_alignement"].isna()]
    return f"""## izzi — Twin Towers

- Bilan {moi['bilan']}, {moi['place']}ᵉ de la ligue, {moi['points']:.1f} points ; statut US-08 : {moi['statut']}
  (âge moyen des titulaires {moi['age_titulaires']:.1f} ans).
- Valeur dynasty du roster : {moi['valeur_totale']:.0f} ({moi['rang_valeur_totale']}ᵉ sur {len(e)}) ; rang par position : {rangs}.

### Alignement de la semaine {derniere + 1}

dispo : « bye » si son équipe NFL ne joue pas cette semaine, sinon le statut de blessure Sleeper (vide = aucun).

{tableau(joueurs(alignement, colonnes_alignement), 1)}

### Reste du roster (banc, IR, taxi)

{tableau(joueurs(reste.assign(statut_roster=reste["statut"]),
                 {**COLONNES_JOUEUR, "statut_roster": "statut", "dispo": f"dispo S{derniere + 1}"}), 1)}
"""


def section_autres_equipes(d, e):
    blocs = ["## Les autres équipes : leurs meilleurs joueurs\n"]
    for _, eq in e[e["display_name"] != MOI].iterrows():
        roster = d["valeurs"][d["valeurs"]["roster_id"] == eq["roster_id"]]
        top = roster.nsmallest(NB_JOUEURS_PAR_EQUIPE, "rang")
        # En Superflex, la profondeur au poste de QB compte : on liste tous leurs QB.
        qb = roster[roster["position"] == "QB"].sort_values("rang")
        def decrire(q):
            infos = [f"{q['age']:.1f} ans" if pd.notna(q["age"]) else "rookie sans match", f"valeur {q['valeur']:.0f}"]
            if pd.notna(q["ppm_projete_2027"]):
                infos.append(f"{q['ppm_projete_2027']:.1f} pts/match 2027")
            return f"{q['nom']} ({', '.join(infos)})"
        liste_qb = "; ".join(decrire(q) for _, q in qb.iterrows()) or "aucun"
        blocs.append(f"### {eq['equipe']} — {eq['bilan']}, {eq['place']}ᵉ, {eq['statut']}, "
                     f"rangs QB/RB/WR/TE {eq['rang_QB']}/{eq['rang_RB']}/{eq['rang_WR']}/{eq['rang_TE']}\n\n"
                     + tableau(joueurs(top), 1) + f"\n\nQB du roster : {liste_qb}.\n")
    return "\n".join(blocs)


def section_choix(d, e):
    """Les choix de repêchage de chaque équipe (2 premières rondes en détail, les autres en total)."""
    c = d["choix"]
    lignes = []
    for _, eq in e.sort_values("valeur_choix", ascending=False).iterrows():
        siens = c[c["proprietaire"] == eq["roster_id"]].sort_values(["saison", "ronde", "rang_dans_ronde"])
        hauts = siens[siens["ronde"] <= 2]
        detail = ", ".join(f"{x['libelle']}{'' if x['origine'] == eq['roster_id'] else ' (de ' + x['equipe_origine'].split(' (')[0] + ')'} "
                           f"{x['valeur']:.0f}" for _, x in hauts.iterrows()) or "aucun"
        bas = siens[siens["ronde"] > 2]
        lignes.append(f"- **{eq['equipe']}** — {len(siens)} choix, valeur {eq['valeur_choix']:.0f} "
                      f"(rang {eq['rang_valeur_choix']}) ; rondes 1-2 : {detail} ; rondes 3-5 : {len(bas)} choix, "
                      f"valeur {bas['valeur'].sum():.0f}.")
    return f"""## Choix de repêchage (US-13)

Valeur d'un choix = valeur attendue du joueur choisi à ce rang (repêchages 2024-2026 de la ligue), × 0,85 par année
d'attente après {c['saison'].min()}. Même échelle que la valeur des joueurs. Le rang dans la ronde (R1.03 = 3ᵉ choix
de la 1ʳᵉ ronde) est estimé par le classement actuel pour la première saison, puis par la moyenne du
classement et de la valeur du roster : l'équipe la plus faible choisit 1ʳᵉ. Repères {c['saison'].min()} :
R1.01 {c.loc[c['numero'] == 1, 'valeur'].iloc[0]:.0f}, R1.06 {c.loc[(c['numero'] == 6) & (c['saison'] == c['saison'].min()), 'valeur'].iloc[0]:.0f},
R1.12 {c.loc[(c['numero'] == 12) & (c['saison'] == c['saison'].min()), 'valeur'].iloc[0]:.0f}, R2.06 {c.loc[(c['numero'] == 18) & (c['saison'] == c['saison'].min()), 'valeur'].iloc[0]:.0f}.

{chr(10).join(lignes)}
"""


def section_ecarts(d, e):
    v = d["valeurs"].merge(e[["roster_id", "equipe", "display_name"]], on="roster_id")
    v = v[v["rang_modele"].notna() & v["rang_marche"].notna() & (v["rang"] <= 100)].copy()
    v["écart"] = v["rang_marche"] - v["rang_modele"]   # positif : notre modèle le classe plus haut que le marché
    colonnes = {**COLONNES_JOUEUR, "equipe": "équipe", "écart": "écart (marché − modèle)"}
    sous_cotes = v[v["display_name"] != MOI].nlargest(NB_ECARTS, "écart")
    surcotes_izzi = v[v["display_name"] == MOI].nsmallest(5, "écart")
    return f"""## Écarts entre notre modèle et le marché (joueurs du top 100)

Écart positif : notre modèle le classe plus haut que le marché (sous-coté par le marché, cible d'achat).
Écart négatif : le marché le classe plus haut que notre modèle (à vendre au prix du marché).

### Sous-cotés chez les autres équipes

{tableau(joueurs(sous_cotes, colonnes), 1)}

### Joueurs d'izzi que le marché cote le plus haut par rapport à notre modèle

{tableau(joueurs(surcotes_izzi, colonnes), 1)}
"""


def section_transactions(d, e, semaines):
    t = d["transactions"]
    t = t[t["statut"] == "complete"].merge(e[["roster_id", "equipe"]], on="roster_id", how="left")

    def resume(groupe):
        parts = []
        for _, m in groupe.iterrows():
            if m["mouvement"] == "pick":
                parts.append(f"{m['equipe']} reçoit le choix {m['detail']}")
            elif m["mouvement"] == "faab" and m["type"] == "trade":
                parts.append(f"{m['equipe']} : {m['detail']} (budget FAAB)")
            elif m["mouvement"] in ("ajout", "retrait"):
                faab = f", FAAB {int(m['enchere_faab'])}" if pd.notna(m["enchere_faab"]) and m["enchere_faab"] > 0 else ""
                verbe = "reçoit" if m["type"] == "trade" and m["mouvement"] == "ajout" else m["mouvement"]
                if m["type"] == "trade" and m["mouvement"] == "retrait":
                    continue
                parts.append(f"{m['equipe']} : {verbe} {m['nom']} ({m['position']}, {m['equipe_nfl']}{faab})")
        return "; ".join(parts)

    echanges = t[t["type"] == "trade"].sort_values("date")
    lignes_echanges = [f"- semaine {g['semaine'].iloc[0]} ({g['date'].iloc[0]:%d/%m}) — {resume(g)}"
                       for _, g in echanges.groupby("transaction_id", sort=False)]
    recentes = t[(t["type"] != "trade") & (t["semaine"] > semaines - SEMAINES_RECENTES) & (t["mouvement"] != "faab")]
    lignes_recentes = [f"- semaine {g['semaine'].iloc[0]} — {resume(g)}"
                       for _, g in recentes.sort_values("date").groupby("transaction_id", sort=False)]
    actifs = (echanges.drop_duplicates(["transaction_id", "equipe"])["equipe"].value_counts()
              .rename_axis("équipe").reset_index(name="échanges cette saison"))
    return f"""## Transactions

### Tous les échanges de la saison ({echanges['transaction_id'].nunique()})

{chr(10).join(lignes_echanges)}

Équipes les plus actives en échange :

{tableau(actifs, 0)}

### Joueurs libres et waivers des {SEMAINES_RECENTES} dernières semaines

{chr(10).join(lignes_recentes)}
"""


def construire_contexte(jour):
    d = charger()
    semaines = int(d["points_semaines"]["semaine"].max())
    e = statut_equipes(d)
    maj = date.fromtimestamp((CLEAN / "points_semaines.parquet").stat().st_mtime)
    entete = (f"# Contexte du rapport hebdomadaire — {jour:%d/%m/%Y}\n\n"
              f"Données collectées le {maj:%d/%m/%Y} (après la semaine {semaines}) ; valeurs dynasty du "
              f"{date.fromtimestamp(VALEURS.stat().st_mtime):%d/%m/%Y}. Généré par rapport.py (US-12).\n")
    sections = [entete, section_ligue(d, e, semaines), section_statuts(e), section_izzi(d, e),
                section_autres_equipes(d, e), section_choix(d, e), section_ecarts(d, e), section_transactions(d, e, semaines)]
    return "\n\n".join(s.strip() for s in sections) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--prompt", action="store_true", help="afficher aussi le gabarit rempli")
    parser.add_argument("--date", type=date.fromisoformat, default=date.today(), help="date du rapport (AAAA-MM-JJ)")
    args = parser.parse_args()

    contexte = construire_contexte(args.date)
    DOSSIER_RAPPORTS.mkdir(exist_ok=True)
    chemin = DOSSIER_RAPPORTS / f"contexte_{args.date:%Y-%m-%d}.md"
    chemin.write_text(contexte, encoding="utf-8")
    if args.prompt:
        gabarit = GABARIT.read_text(encoding="utf-8")
        print(gabarit.replace("{{DATE}}", f"{args.date:%d/%m/%Y}").replace("{{CONTEXTE}}", contexte))
    else:
        print(f"Contexte enregistré : {chemin} ({len(contexte.split())} mots)")


if __name__ == "__main__":
    main()
