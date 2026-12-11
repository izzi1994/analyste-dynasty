"""WAR : victoires au-dessus du remplaçant, par joueur et par semaine (WAR-03).

Utilisation :
    python war.py
    → data/processed/war_hebdo.csv  (une ligne par joueur et par semaine jouée)
    → affiche le top 15 du WAR saison et le WAR des joueurs d'izzi

Entrées :
- data/processed/distributions_semaines.csv (WAR-01) : moyenne et écart-type des scores d'équipe de la semaine ;
- data/processed/references_semaines.csv (WAR-02) : titulaire moyen et remplaçant de chaque position ;
- points de chaque joueur NFL à chaque match : stats nflverse au barème de la ligue, position offensive Sleeper
  (même source que le remplaçant de WAR-02, agents libres compris).

Calcul, pour un joueur et une semaine :
    score avec le joueur      = moyenne de la semaine − titulaire moyen de sa position + points du joueur
    score avec le remplaçant  = moyenne de la semaine − titulaire moyen de sa position + points du remplaçant
    P(victoire)               = Φ((score − moyenne) / (écart-type × √2))     Φ = loi normale centrée réduite
    WAR semaine               = P(victoire avec le joueur) − P(victoire avec le remplaçant)
    WAR saison                = somme des WAR semaine
    WAR par match             = WAR saison / nombre de matchs joués (compare le niveau, sans l'effet des absences)

Seules les semaines où le joueur a joué un match comptent : en semaine de bye ou blessé, on aligne le remplaçant,
donc le joueur n'apporte rien (WAR 0), au lieu de le pénaliser pour un 0.
"""

from math import sqrt
from pathlib import Path

import nflreadpy as nfl
import pandas as pd
from scipy.stats import norm

from equipe import charger_joueurs
from war_distributions import roster_id_moi
from war_references import stats_semaine

DISTRIBUTIONS = Path("data/processed/distributions_semaines.csv")
REFERENCES = Path("data/processed/references_semaines.csv")
SORTIE = Path("data/processed/war_hebdo.csv")


def equipes_fantasy():
    """player_id Sleeper → nom de l'équipe fantasy qui l'a sur son roster aujourd'hui."""
    roster = pd.read_csv("data/raw/roster_joueurs.csv", dtype={"player_id": str})
    rosters = pd.read_csv("data/raw/rosters.csv", dtype={"owner_id": str})
    gerants = pd.read_csv("data/raw/gerants.csv", dtype={"user_id": str})
    noms = rosters.merge(gerants, left_on="owner_id", right_on="user_id")
    noms["equipe_fantasy"] = noms["team_name"].fillna(noms["display_name"]) + " (" + noms["display_name"] + ")"
    return roster.merge(noms[["roster_id", "equipe_fantasy"]], on="roster_id").set_index("player_id")


def war_hebdo(points, distributions, references):
    d = (points.merge(distributions, on="semaine")
         .merge(references, on=["semaine", "position"]))
    base = d["moyenne"] - d["pts_titulaire_moyen"]
    d["score_joueur"] = base + d["points"]
    d["score_remplacant"] = base + d["pts_remplacement"]
    echelle = d["ecart_type"] * sqrt(2)
    d["p_joueur"] = norm.cdf((d["score_joueur"] - d["moyenne"]) / echelle)
    d["p_remplacant"] = norm.cdf((d["score_remplacant"] - d["moyenne"]) / echelle)
    d["war"] = d["p_joueur"] - d["p_remplacant"]
    return d


def main():
    joueurs_sleeper = charger_joueurs()
    distributions = pd.read_csv(DISTRIBUTIONS)
    references = pd.read_csv(REFERENCES)

    stats = stats_semaine(nfl.get_current_season(), joueurs_sleeper)
    points = (stats[stats["week"].isin(distributions["semaine"])]
              .rename(columns={"week": "semaine", "player_display_name": "nom", "team": "equipe_nfl"})
              [["semaine", "sleeper_id", "nom", "position", "equipe_nfl", "points"]])
    d = war_hebdo(points, distributions, references)

    roster = equipes_fantasy()
    d["equipe_fantasy"] = d["sleeper_id"].map(roster["equipe_fantasy"]).fillna("agent libre")
    colonnes = ["semaine", "sleeper_id", "nom", "position", "equipe_nfl", "equipe_fantasy", "points",
                "moyenne", "ecart_type", "pts_titulaire_moyen", "pts_remplacement",
                "score_joueur", "score_remplacant", "p_joueur", "p_remplacant", "war"]
    d = d.sort_values(["semaine", "war"], ascending=[True, False])[colonnes]
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    d.round(4).to_csv(SORTIE, index=False, encoding="utf-8")

    saison = (d.groupby(["sleeper_id", "nom", "position", "equipe_fantasy"], dropna=False)
              .agg(matchs=("war", "size"), pts_par_match=("points", "mean"), war=("war", "sum"))
              .reset_index().sort_values("war", ascending=False).reset_index(drop=True))
    saison["war_par_match"] = saison["war"] / saison["matchs"]
    saison.insert(0, "rang", saison.index + 1)
    affichage = saison.drop(columns="sleeper_id").round({"pts_par_match": 1, "war": 2, "war_par_match": 3})

    print(f"WAR saison, semaines {distributions['semaine'].min()} à {distributions['semaine'].max()} "
          f"({len(saison)} joueurs)\n\nTop 15 :")
    print(affichage.head(15).to_string(index=False))
    moi = set(roster.index[roster["roster_id"] == roster_id_moi()])
    print("\nJoueurs d'izzi (roster actuel) :")
    print(affichage[saison["sleeper_id"].isin(moi)].to_string(index=False))
    print(f"\n→ {SORTIE}")


if __name__ == "__main__":
    main()
