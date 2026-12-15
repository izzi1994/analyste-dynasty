"""Historique fantasy des 4 dernières saisons NFL complètes, au barème de la ligue Sleeper.

Les stats viennent de nflverse (librairie nflreadpy), une ligne par joueur et par match.
On calcule les points fantasy de chaque match avec les règles de pointage de la ligue,
puis on agrège par joueur et par saison.

Fichier produit (écrasé à chaque lancement) :
    data/historique.parquet  1 ligne par joueur QB/RB/WR/TE et par saison :
        saison, player_id (Sleeper), gsis_id (nflverse), nom, position, equipe_nfl,
        age (au 1er septembre de la saison), matchs, points, points_par_match

Lien entre les identifiants :
    nflverse identifie les joueurs par leur gsis_id (ex. "00-0033873"), Sleeper par son player_id ("4046").
    1. Table de correspondance de nflverse (load_ff_playerids, maintenue par DynastyProcess),
       qui donne pour chaque joueur son gsis_id ET son sleeper_id. Source principale.
    2. À défaut, le champ gsis_id de la base Sleeper (data/players_nfl.json). Moins fiable : il
       contient des erreurs (Ryan Izzo y porte le gsis_id de Tyler Conklin).
    Les joueurs sans correspondance sont listés puis écartés.

Utilisation :
    python nettoyage.py   # si data/clean/ligue.parquet n'existe pas encore (barème de la ligue)
    python historique.py
"""

from datetime import date
from pathlib import Path

import nflreadpy as nfl
import pandas as pd

from equipe import charger_joueurs

from contexte import Chemin

# Ligue d'izzi : data/historique.parquet, versionné (DEP-02). Une autre ligue a son propre barème : son historique
# est calculé dans data/ligues/<league_id>/historique.parquet (donnees_saison.py).
FICHIER_SORTIE = Chemin("historique.parquet")
NB_SAISONS = 4
POSITIONS = ["QB", "RB", "WR", "TE"]

# Règle de pointage Sleeper → colonne(s) des stats nflverse correspondantes.
# Seules les règles qui concernent un joueur offensif sont utiles ici ; celles de la défense
# d'équipe (def_*, pts_allow_*, sack, int, ff, fum_rec…) et du kicker (fgm_*, xpm…) sont ignorées.
STATS_PAR_REGLE = {
    "pass_yd": ["passing_yards"],
    "pass_td": ["passing_tds"],
    "pass_int": ["passing_interceptions"],
    "pass_2pt": ["passing_2pt_conversions"],
    "rush_yd": ["rushing_yards"],
    "rush_td": ["rushing_tds"],
    "rush_2pt": ["rushing_2pt_conversions"],
    "rec": ["receptions"],
    "rec_yd": ["receiving_yards"],
    "rec_td": ["receiving_tds"],
    "rec_2pt": ["receiving_2pt_conversions"],
    # Fumble perdu, quelle que soit l'action (sack, course, réception).
    "fum_lost": ["sack_fumbles_lost", "rushing_fumbles_lost", "receiving_fumbles_lost"],
    "fum_rec_td": ["fumble_recovery_tds"],  # TD sur un fumble récupéré
    "st_td": ["special_teams_tds"],         # TD sur retour de punt / kickoff
}
# Règles offensives de Sleeper que nflverse ne permet pas de calculer, signalées si la ligue les utilise.
NON_CALCULABLES = ["st_ff", "st_fum_rec", "fum", "bonus_rec_te", "bonus_pass_yd_300", "bonus_rush_yd_100",
                   "bonus_rec_yd_100", "pass_sack", "pass_inc", "rush_att", "pass_att", "pass_cmp"]


def dernieres_saisons_completes(n):
    """Les n dernières saisons terminées : la saison en cours (nflverse) n'est jamais incluse."""
    en_cours = nfl.get_current_season()
    return list(range(en_cours - n, en_cours))


def bareme_ligue():
    """Règles de pointage de la ligue, lues dans les données nettoyées (US-06)."""
    ligue = pd.read_parquet(Chemin("clean/ligue.parquet"))
    colonnes = [c for c in ligue.columns if c.startswith("scoring_settings.")]
    bareme = {c.removeprefix("scoring_settings."): float(ligue[c].iloc[0]) for c in colonnes}
    ignorees = [r for r in NON_CALCULABLES if bareme.get(r)]
    if ignorees:
        print(f"Attention : règles de la ligue non calculables avec nflverse, ignorées : {', '.join(ignorees)}")
    return bareme


def points_par_match(stats, bareme):
    """Points fantasy de chaque ligne (un joueur, un match) selon le barème de la ligue."""
    points = pd.Series(0.0, index=stats.index)
    for regle, colonnes in STATS_PAR_REGLE.items():
        valeur = bareme.get(regle, 0)
        if valeur:
            points += stats[colonnes].fillna(0).sum(axis=1) * valeur
    return points


def table_identifiants(joueurs_sleeper):
    """gsis_id (nflverse) → player_id Sleeper : table nflverse d'abord, base Sleeper en secours."""
    ff = nfl.load_ff_playerids().to_pandas()[["gsis_id", "sleeper_id"]].dropna()
    ff["sleeper_id"] = ff["sleeper_id"].astype("int64").astype(str)
    # Quelques gsis_id apparaissent deux fois dans la table : on garde la première correspondance.
    correspondance = ff.drop_duplicates("gsis_id").set_index("gsis_id")["sleeper_id"].to_dict()
    for pid, j in joueurs_sleeper.items():
        gsis = (j.get("gsis_id") or "").strip()
        if gsis and gsis not in correspondance:
            correspondance[gsis] = pid
    return correspondance


def age_au(naissance, saison):
    """Âge au 1er septembre de la saison (début de saison NFL), en années décimales."""
    if pd.isna(naissance):
        return None
    return round((pd.Timestamp(date(saison, 9, 1)) - naissance).days / 365.25, 1)


def main():
    saisons = dernieres_saisons_completes(NB_SAISONS)
    bareme = bareme_ligue()
    joueurs_sleeper = charger_joueurs()

    print(f"Téléchargement des stats nflverse, saisons {saisons[0]} à {saisons[-1]}...")
    stats = nfl.load_player_stats(saisons, summary_level="week").to_pandas()
    # Saison régulière seulement : les playoffs NFL ne concernent qu'une partie des équipes.
    stats = stats[(stats["season_type"] == "REG") & stats["position"].isin(POSITIONS)].copy()
    stats["points"] = points_par_match(stats, bareme)

    # Contrôle : avec un barème PPR standard, nos points doivent coller à ceux calculés par nflverse.
    ecart = (stats["points"] - stats["fantasy_points_ppr"]).abs()
    print(f"Contrôle vs points PPR de nflverse : écart moyen {ecart.mean():.3f} pt/match, "
          f"{(ecart > 0.01).mean():.1%} des matchs différents")

    # Une ligne par joueur et par saison. La dernière équipe de la saison est gardée (joueurs échangés).
    stats = stats.sort_values(["season", "week"])
    saison = (stats.groupby(["player_id", "season"])
              .agg(nom=("player_display_name", "last"), position_nflverse=("position", "last"),
                   equipe_nfl=("team", "last"), matchs=("game_id", "nunique"), points=("points", "sum"))
              .reset_index().rename(columns={"player_id": "gsis_id", "season": "saison"}))

    # Lien gsis_id → player_id Sleeper.
    correspondance = table_identifiants(joueurs_sleeper)
    saison["player_id"] = saison["gsis_id"].map(correspondance)
    sans_lien = saison[saison["player_id"].isna()]
    if len(sans_lien):
        print(f"{sans_lien['gsis_id'].nunique()} joueur(s) sans player_id Sleeper, écarté(s) "
              f"({sans_lien['points'].sum():.1f} points au total) : "
              + ", ".join(sorted(sans_lien["nom"].unique())))
    saison = saison.dropna(subset=["player_id"]).copy()

    # Position et date de naissance : celles de Sleeper (la référence de la ligue), sinon nflverse.
    infos = saison["player_id"].map(joueurs_sleeper)
    saison["position"] = [i.get("position") if i and i.get("position") in POSITIONS else p
                          for i, p in zip(infos, saison["position_nflverse"])]
    naissance = pd.to_datetime([i.get("birth_date") if i else None for i in infos])
    saison["age"] = [age_au(n, s) for n, s in zip(naissance, saison["saison"])]
    saison["points"] = saison["points"].round(2)
    saison["points_par_match"] = (saison["points"] / saison["matchs"]).round(2)

    colonnes = ["saison", "player_id", "gsis_id", "nom", "position", "equipe_nfl", "age",
                "matchs", "points", "points_par_match"]
    saison = saison[colonnes].sort_values(["saison", "points"], ascending=[True, False])

    FICHIER_SORTIE.parent.mkdir(parents=True, exist_ok=True)
    saison.to_parquet(FICHIER_SORTIE, index=False)
    print(f"{len(saison)} lignes ({saison['player_id'].nunique()} joueurs) enregistrées dans {FICHIER_SORTIE}")
    print(f"Âge inconnu pour {saison['age'].isna().sum()} ligne(s).")


if __name__ == "__main__":
    main()
