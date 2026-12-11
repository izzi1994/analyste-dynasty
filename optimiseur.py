"""Optimiseur d'alignement d'izzi pour la semaine à venir (OPT-03).

Utilisation :
    python optimiseur.py                # roster d'izzi en direct sur l'API Sleeper
    python optimiseur.py --hors-ligne   # roster de data/raw/roster_joueurs.csv (collecte.py)
    → data/processed/alignement_izzi.csv  (une ligne par joueur : case choisie ou raison d'être sur le banc)
    → affiche l'alignement optimal, le banc, et la comparaison avec l'alignement actuel dans Sleeper

Entrées :
- data/processed/projections_semaine.csv (OPT-01) : points projetés de chaque joueur pour la semaine à venir ;
- règles d'alignement de la ligue (OPT-02, regles_alignement.py) : 11 cases et positions admises ;
- roster d'izzi (Sleeper) : joueurs, IR (reserve), taxi, titulaires actuels ;
- base des joueurs Sleeper (cache d'un jour, equipe.py) : équipe NFL, positions et statut de blessure ;
- calendrier nflverse : équipes en bye la semaine projetée.

Méthode : maximiser la somme des points projetés des 11 titulaires, chaque case recevant un joueur admis
(positions_joueur) et chaque joueur au plus une case. C'est un problème d'affectation : il est résolu exactement par
scipy.optimize.linear_sum_assignment (algorithme hongrois), pas par un remplissage glouton case par case. Le glouton
peut se tromper avec les FLEX : placer d'abord le meilleur RB en SUPER_FLEX peut priver une case RB, alors que
le QB 2 y aurait rapporté plus.

Joueurs écartés avant l'optimisation (raison affichée) :
- en IR ou dans le taxi squad : Sleeper ne permet pas de les aligner ;
- en bye : leur équipe NFL n'a pas de match la semaine projetée ;
- blessés : statut Sleeper Out, IR, PUP, Sus (suspendu), NA (non disponible) ou Doubtful (très rarement aligné).
  Les Questionable restent alignables, avec leur projection entière, et sont signalés : à revoir avant le match.
Un joueur sans projection (aucun match joué cette saison) vaut 0 point. S'il manque de joueurs disponibles pour
une case, elle reste vide.
"""

import sys
from pathlib import Path

import nflreadpy as nfl
import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment

from equipe import charger_joueurs
from ligue import API, LEAGUE_ID, get_json
from rapport import MOI
from regles_alignement import ROSTER_JOUEURS, lire_regles, positions_joueur
from war_distributions import roster_id_moi

PROJECTIONS = Path("data/processed/projections_semaine.csv")
SORTIE = Path(f"data/processed/alignement_{MOI}.csv")
BLESSES = {"Out", "IR", "PUP", "Sus", "NA", "Doubtful"}
A_SURVEILLER = {"Questionable"}
EQUIPES_SLEEPER_NFLVERSE = {"LAR": "LA"}  # codes d'équipe qui diffèrent entre Sleeper et nflverse
INTERDIT = -1e9  # score d'un joueur dans une case qui ne l'admet pas


def roster_moi(hors_ligne: bool) -> dict:
    """Joueurs, IR, taxi et titulaires actuels d'izzi : en direct (API Sleeper) ou depuis data/raw."""
    rid = roster_id_moi()
    if not hors_ligne:
        roster = next(r for r in get_json(f"{API}/league/{LEAGUE_ID}/rosters") if r["roster_id"] == rid)
        return {"source": "API Sleeper (en direct)", "joueurs": roster.get("players") or [],
                "ir": set(roster.get("reserve") or []), "taxi": set(roster.get("taxi") or []),
                "titulaires": [p for p in roster.get("starters") or [] if p != "0"]}
    r = pd.read_csv(ROSTER_JOUEURS, dtype={"player_id": str})
    r = r[r["roster_id"] == rid]
    return {"source": f"{ROSTER_JOUEURS} (hors ligne)", "joueurs": r["player_id"].tolist(),
            "ir": set(r.loc[r["statut"] == "ir", "player_id"]), "taxi": set(r.loc[r["statut"] == "taxi", "player_id"]),
            "titulaires": r.loc[r["statut"] == "titulaire", "player_id"].tolist()}


def equipes_en_bye(semaine: int) -> set[str]:
    calendrier = nfl.load_schedules([nfl.get_current_season()]).to_pandas()
    calendrier = calendrier[calendrier["game_type"] == "REG"]
    toutes = set(calendrier["home_team"]) | set(calendrier["away_team"])
    du_jour = calendrier[calendrier["week"] == semaine]
    return toutes - set(du_jour["home_team"]) - set(du_jour["away_team"])


def candidats(roster: dict, joueurs_sleeper: dict, projections: pd.DataFrame, bye: set[str]) -> pd.DataFrame:
    """Une ligne par joueur du roster : positions admises, projection, blessure et raison d'être écarté (vide si
    alignable)."""
    lignes = []
    for pid in roster["joueurs"]:
        j = joueurs_sleeper.get(pid, {})
        equipe = j.get("team") or ""
        blessure = j.get("injury_status") or ""
        if pid in roster["ir"]:
            ecarte = "IR"
        elif pid in roster["taxi"]:
            ecarte = "taxi"
        elif EQUIPES_SLEEPER_NFLVERSE.get(equipe, equipe) in bye:
            ecarte = "bye"
        elif blessure in BLESSES:
            ecarte = f"blessé ({blessure})"
        elif not equipe:
            ecarte = "sans équipe NFL"
        else:
            ecarte = ""
        lignes.append({"sleeper_id": pid, "nom": j.get("full_name") or pid, "positions": positions_joueur(j),
                       "equipe_nfl": equipe, "blessure": blessure, "ecarte": ecarte,
                       "projection": projections.get(pid, np.nan), "titulaire_actuel": pid in roster["titulaires"]})
    d = pd.DataFrame(lignes)
    d["sans_projection"] = d["projection"].isna()
    d["projection"] = d["projection"].fillna(0.0)
    return d


def optimiser(cases: list[dict], d: pd.DataFrame) -> pd.Series:
    """Case attribuée à chaque joueur alignable (index de d → indice de case), par affectation exacte."""
    alignables = d[d["ecarte"] == ""]
    gains = np.array([[j["projection"] if set(j["positions"]) & set(c["positions"]) else INTERDIT
                       for _, j in alignables.iterrows()] for c in cases]).reshape(len(cases), len(alignables))
    lignes, colonnes = linear_sum_assignment(gains, maximize=True)
    gardes = gains[lignes, colonnes] > INTERDIT / 2  # une case sans joueur admis disponible reste vide
    return pd.Series(lignes[gardes], index=alignables.index[colonnes[gardes]])


def main():
    hors_ligne = "--hors-ligne" in sys.argv
    projections_csv = pd.read_csv(PROJECTIONS, dtype={"sleeper_id": str})
    semaine = int(projections_csv["semaine"].iloc[0])
    projections = projections_csv.dropna(subset=["sleeper_id"]).set_index("sleeper_id")["projection"]
    regles = lire_regles()
    cases = regles["cases"]
    roster = roster_moi(hors_ligne)
    bye = equipes_en_bye(semaine)

    d = candidats(roster, charger_joueurs(), projections, bye)
    affectation = optimiser(cases, d)
    d["case"] = d.index.map(lambda i: cases[affectation[i]]["case"] if i in affectation.index else "")
    d["ordre"] = d.index.map(lambda i: affectation.get(i, len(cases)))

    print(f"Alignement optimal d'{MOI}, semaine {semaine} (roster : {roster['source']} ; "
          f"équipes en bye : {', '.join(sorted(bye)) or 'aucune'})\n")
    titulaires = d[d["case"] != ""].sort_values("ordre")
    vue = titulaires[["case", "nom", "equipe_nfl", "projection", "blessure"]].copy()
    vue["blessure"] = vue["blessure"].where(vue["blessure"].isin(A_SURVEILLER), "")
    print(vue.round(1).to_string(index=False))
    vides = len(cases) - len(titulaires)
    print(f"\nTotal projeté : {titulaires['projection'].sum():.1f} points"
          + (f" ({vides} case(s) vide(s) faute de joueur disponible)" if vides else ""))
    douteux = titulaires[titulaires["blessure"].isin(A_SURVEILLER)]
    if len(douteux):
        print(f"À surveiller avant le match (Questionable) : {', '.join(douteux['nom'])}")

    banc = d[d["case"] == ""].copy()
    banc["raison"] = banc["ecarte"].replace("", "moins bon projeté")
    banc = banc.sort_values(["raison", "projection"], ascending=[True, False])
    print("\nBanc :")
    print(banc[["nom", "positions", "equipe_nfl", "projection", "raison"]]
          .assign(positions=lambda b: b["positions"].map("/".join)).round(1).to_string(index=False))

    actuels = d[d["titulaire_actuel"]]
    total_actuel = actuels.loc[actuels["ecarte"] == "", "projection"].sum()
    print(f"\nAlignement actuel dans Sleeper : {total_actuel:.1f} points projetés (joueurs écartés comptés 0), "
          f"soit {titulaires['projection'].sum() - total_actuel:+.1f} pour l'alignement optimal.")
    entrent = titulaires[~titulaires["titulaire_actuel"]]
    sortent = actuels[actuels["case"] == ""]
    if len(entrent) or len(sortent):
        print(f"Faire entrer : {', '.join(f'{n} ({p:.1f})' for n, p in zip(entrent['nom'], entrent['projection']))}")
        print(f"Faire sortir : {', '.join(f'{n} ({p:.1f}' + (f', {e}' if e else '') + ')' for n, p, e in zip(sortent['nom'], sortent['projection'], sortent['ecarte']))}")
    if d["sans_projection"].any():
        print(f"Sans projection (aucun match joué), comptés 0 : {', '.join(d.loc[d['sans_projection'], 'nom'])}")

    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    sortie = d.sort_values(["ordre", "projection"], ascending=[True, False]).assign(
        semaine=semaine, positions=lambda x: x["positions"].map("/".join),
        raison_banc=lambda x: np.where(x["case"] == "", x["ecarte"].replace("", "moins bon projeté"), ""))
    sortie[["semaine", "case", "sleeper_id", "nom", "positions", "equipe_nfl", "projection", "blessure",
            "raison_banc", "titulaire_actuel"]].round(2).to_csv(SORTIE, index=False, encoding="utf-8")
    print(f"\n→ {SORTIE}")


if __name__ == "__main__":
    main()
