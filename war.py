"""WAR : victoires au-dessus du remplaçant, par joueur et par semaine (WAR-03, statuts WAR-04).

Utilisation :
    python war.py
    → data/processed/war_hebdo.csv  (une ligne par joueur et par semaine de la ligue, avec son statut)
    → affiche le top 15 du WAR saison, le WAR des joueurs d'izzi et les 10 plus grands écarts entre WAR total
      et WAR par match

Entrées :
- data/processed/distributions_semaines.csv (WAR-01) : moyenne et écart-type des scores d'équipe de la semaine ;
- data/processed/references_semaines.csv (WAR-02) : titulaire moyen et remplaçant de chaque position ;
- points de chaque joueur NFL à chaque match : stats nflverse au barème de la ligue, position offensive Sleeper
  (même source que le remplaçant de WAR-02, agents libres compris) ;
- calendrier, effectifs hebdomadaires et snaps nflverse, pour le statut de chaque semaine.

Statut d'un joueur pour une semaine (joueurs ayant au moins un match dans les stats de la saison) :
- « bye »    : son équipe NFL de la semaine (effectifs hebdomadaires nflverse, qui n'ont pas de ligne en semaine
               de bye : on reprend alors l'équipe de la semaine précédente) n'a pas de match au calendrier ;
- « absent » : son équipe a joué, mais lui n'apparaît ni dans les stats ni dans les snaps (blessure, inactif,
               suspension, ou sans équipe cette semaine-là) ;
- « joué »   : sinon. Un joueur présent dans les snaps mais pas dans les stats a joué sans marquer : 0 point.

Calcul, pour un joueur et une semaine :
    score avec le joueur      = moyenne de la semaine − titulaire moyen de sa position + points du joueur
    score avec le remplaçant  = moyenne de la semaine − titulaire moyen de sa position + points du remplaçant
    P(victoire)               = Φ((score − moyenne) / (écart-type × √2))     Φ = loi normale centrée réduite
    WAR semaine               = P(victoire avec le joueur) − P(victoire avec le remplaçant)
    WAR saison                = somme des WAR semaine
    WAR par match             = WAR saison / nombre de matchs joués (compare le niveau, sans l'effet des absences)

Le WAR n'est calculé que pour les semaines « joué » : il reste vide (pas 0) en bye et en absence.

Deux mesures saison :
- WAR total     = somme des WAR semaine : la contribution réelle à l'équipe, absences comprises ;
- WAR par match = WAR total / matchs joués : le niveau du joueur quand il est sur le terrain.
Pour les comparer sur la même échelle (des victoires), on extrapole le WAR par match à tous les matchs de son
équipe (joués + absences, byes exclus) : écart = WAR par match × matchs possibles − WAR total
                                                = WAR par match × absences,
soit les victoires perdues à cause des absences. Le classement des écarts ne retient que les joueurs avec au moins
MIN_MATCHS_ECART matchs joués : en dessous, le WAR par match est trop instable.
"""

from math import sqrt
from pathlib import Path

import nflreadpy as nfl
import pandas as pd
from scipy.stats import norm

from contexte import Chemin, courant
from equipe import charger_joueurs
from war_distributions import roster_id_moi
from war_references import stats_semaine

DISTRIBUTIONS = Chemin("processed/distributions_semaines.csv")
REFERENCES = Chemin("processed/references_semaines.csv")
SORTIE = Chemin("processed/war_hebdo.csv")
MIN_MATCHS_ECART = 4


def equipes_fantasy():
    """player_id Sleeper → nom de l'équipe fantasy qui l'a sur son roster aujourd'hui."""
    roster = pd.read_csv(Chemin("raw/roster_joueurs.csv"), dtype={"player_id": str})
    rosters = pd.read_csv(Chemin("raw/rosters.csv"), dtype={"owner_id": str})
    gerants = pd.read_csv(Chemin("raw/gerants.csv"), dtype={"user_id": str})
    noms = rosters.merge(gerants, left_on="owner_id", right_on="user_id")
    noms["equipe_fantasy"] = noms["team_name"].fillna(noms["display_name"]) + " (" + noms["display_name"] + ")"
    return roster.merge(noms[["roster_id", "equipe_fantasy"]], on="roster_id").set_index("player_id")


def statuts(points, saison, semaines):
    """Une ligne par (joueur, semaine de la ligue) avec équipe NFL, statut et points (vides hors « joué").

    points : une ligne par match présent dans les stats (gsis_id, semaine, sleeper_id, nom, position, equipe_nfl,
    points). Les joueurs gardent leur nom et leur position de la saison.
    """
    joueurs = points.drop_duplicates("gsis_id", keep="last")[["gsis_id", "sleeper_id", "nom", "position"]]
    grille = joueurs.merge(pd.DataFrame({"semaine": semaines}), how="cross")

    # Équipe NFL de chaque semaine : effectifs hebdomadaires, sinon l'équipe du match dans les stats.
    effectifs = nfl.load_rosters_weekly([saison]).to_pandas()
    effectifs = effectifs[effectifs["game_type"] == "REG"]
    equipe_semaine = (effectifs.dropna(subset=["gsis_id"]).drop_duplicates(["gsis_id", "week"], keep="last")
                      .set_index(["gsis_id", "week"])["team"])
    cle = pd.MultiIndex.from_frame(grille[["gsis_id", "semaine"]])
    grille["equipe_nfl"] = equipe_semaine.reindex(cle).to_numpy()
    grille = grille.merge(points[["gsis_id", "semaine", "equipe_nfl", "points"]], on=["gsis_id", "semaine"],
                          how="left", suffixes=("", "_stats"))
    grille["equipe_nfl"] = grille["equipe_nfl_stats"].fillna(grille["equipe_nfl"])
    # Les effectifs hebdomadaires n'ont pas de ligne en semaine de bye : l'équipe manquante est reprise de la
    # semaine précédente du joueur, sinon de la suivante.
    grille = grille.sort_values(["gsis_id", "semaine"]).reset_index(drop=True)
    grille["equipe_nfl"] = grille.groupby("gsis_id")["equipe_nfl"].transform(lambda e: e.ffill().bfill())

    # Équipes avec un match chaque semaine (calendrier de saison régulière).
    calendrier = nfl.load_schedules([saison]).to_pandas()
    calendrier = calendrier[calendrier["game_type"] == "REG"]
    en_match = set(zip(calendrier["week"], calendrier["home_team"])) | set(zip(calendrier["week"],
                                                                               calendrier["away_team"]))
    # Présence dans les snaps (identifiant PFR, relié au gsis_id par les effectifs).
    snaps = nfl.load_snap_counts([saison]).to_pandas()
    snaps = snaps[(snaps["game_type"] == "REG")
                  & (snaps[["offense_snaps", "defense_snaps", "st_snaps"]].fillna(0).sum(axis=1) > 0)]
    pfr_gsis = effectifs.dropna(subset=["pfr_id", "gsis_id"]).drop_duplicates("pfr_id").set_index("pfr_id")["gsis_id"]
    present_snaps = set(zip(snaps["pfr_player_id"].map(pfr_gsis), snaps["week"]))

    a_un_match = pd.Series(list(zip(grille["semaine"], grille["equipe_nfl"])), index=grille.index).isin(en_match)
    dans_stats = grille["points"].notna()
    dans_snaps = pd.Series(list(zip(grille["gsis_id"], grille["semaine"])), index=grille.index).isin(present_snaps)
    grille["statut"] = "absent"
    grille.loc[dans_stats | dans_snaps, "statut"] = "joué"
    # Un joueur sans stats ni snaps dont l'équipe n'avait pas de match : bye. Un joueur avec des stats a joué,
    # même si l'effectif hebdomadaire le place ailleurs (échange en cours de semaine).
    grille.loc[~a_un_match & ~(dans_stats | dans_snaps) & grille["equipe_nfl"].notna(), "statut"] = "bye"
    grille.loc[(grille["statut"] == "joué") & ~dans_stats, "points"] = 0.0
    return grille


def war_hebdo(points, distributions, references):
    """WAR de chaque ligne ; vide (NaN) pour les lignes sans points (bye, absent)."""
    d = (points.merge(distributions, on="semaine", how="left")
         .merge(references, on=["semaine", "position"], how="left"))
    base = d["moyenne"] - d["pts_titulaire_moyen"]
    d["score_joueur"] = base + d["points"]
    d["score_remplacant"] = base + d["pts_remplacement"]
    echelle = d["ecart_type"] * sqrt(2)
    d["p_joueur"] = norm.cdf((d["score_joueur"] - d["moyenne"]) / echelle)
    d["p_remplacant"] = norm.cdf((d["score_remplacant"] - d["moyenne"]) / echelle)
    d["war"] = d["p_joueur"] - d["p_remplacant"]
    return d


def mesures_saison(d):
    """Une ligne par joueur : matchs, absences, byes, WAR total, WAR par match et écart entre les deux."""
    d = d.assign(joue=d["statut"] == "joué", absent=d["statut"] == "absent", bye=d["statut"] == "bye")
    resume = (d.groupby(["sleeper_id", "nom", "position", "equipe_fantasy"], dropna=False)
              .agg(matchs=("joue", "sum"), absences=("absent", "sum"), byes=("bye", "sum"),
                   pts_par_match=("points", "mean"), war_total=("war", "sum"))
              .reset_index())
    resume["war_par_match"] = resume["war_total"] / resume["matchs"]
    resume["ecart"] = resume["war_par_match"] * (resume["matchs"] + resume["absences"]) - resume["war_total"]
    return resume.sort_values("war_total", ascending=False).reset_index(drop=True)


def main():
    joueurs_sleeper = charger_joueurs()
    distributions = pd.read_csv(DISTRIBUTIONS)
    references = pd.read_csv(REFERENCES)

    saison = nfl.get_current_season()
    stats = stats_semaine(saison, joueurs_sleeper)
    points = (stats[stats["week"].isin(distributions["semaine"])]
              .rename(columns={"player_id": "gsis_id", "week": "semaine", "player_display_name": "nom",
                               "team": "equipe_nfl"})
              [["gsis_id", "semaine", "sleeper_id", "nom", "position", "equipe_nfl", "points"]])
    d = war_hebdo(statuts(points, saison, sorted(distributions["semaine"])), distributions, references)

    roster = equipes_fantasy()
    d["equipe_fantasy"] = d["sleeper_id"].map(roster["equipe_fantasy"]).fillna("agent libre")
    colonnes = ["semaine", "sleeper_id", "nom", "position", "equipe_nfl", "equipe_fantasy", "statut", "points",
                "moyenne", "ecart_type", "pts_titulaire_moyen", "pts_remplacement",
                "score_joueur", "score_remplacant", "p_joueur", "p_remplacant", "war"]
    d = d.sort_values(["semaine", "war"], ascending=[True, False], na_position="last")[colonnes]
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    d.round(4).to_csv(SORTIE, index=False, encoding="utf-8")

    print(f"Statuts des {len(d)} lignes joueur-semaine : {d['statut'].value_counts().to_dict()}")

    resume = mesures_saison(d)
    resume.insert(0, "rang", resume.index + 1)
    affichage = resume.drop(columns="sleeper_id").round({"pts_par_match": 1, "war_total": 2,
                                                         "war_par_match": 3, "ecart": 2})
    colonnes_resume = ["rang", "nom", "position", "equipe_fantasy", "matchs", "absences", "byes", "pts_par_match",
                       "war_total", "war_par_match"]

    print(f"\nWAR saison, semaines {distributions['semaine'].min()} à {distributions['semaine'].max()} "
          f"({len(resume)} joueurs)\n\nTop 15 :")
    print(affichage[colonnes_resume].head(15).to_string(index=False))
    moi = set(roster.index[roster["roster_id"] == roster_id_moi()])
    print(f"\nJoueurs de {courant().pseudo} (roster actuel) :")
    print(affichage.loc[resume["sleeper_id"].isin(moi), colonnes_resume].to_string(index=False))
    print(f"\n10 plus grands écarts WAR par match × matchs possibles − WAR total "
          f"(victoires perdues aux absences, au moins {MIN_MATCHS_ECART} matchs joués) :")
    ecarts = affichage[resume["matchs"] >= MIN_MATCHS_ECART].sort_values("ecart", ascending=False)
    print(ecarts[colonnes_resume + ["ecart"]].head(10).to_string(index=False))
    print(f"\n→ {SORTIE}")


if __name__ == "__main__":
    main()
