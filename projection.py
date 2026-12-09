"""Modèle de projection des points par match de la saison suivante (US-10, amélioré).

Utilisé par modele_projection.ipynb (évaluation) et valeur_dynasty.ipynb (valeur dynasty).

Amélioration par rapport à la première version d'US-10 :
    1. Régression vers la moyenne (« shrinkage ») : les points par match d'un joueur qui a peu joué sont
       ramenés vers la moyenne de sa position, d'autant plus qu'il a joué peu de matchs :
           ppm ajusté = (matchs × ppm + k × moyenne de la position) / (matchs + k)
       k (« matchs fictifs à la moyenne ») est estimé à partir des données match par match :
           k = variance d'un match à l'autre / variance du vrai niveau entre joueurs
    2. Les matchs joués (ramenés à une saison de 17 matchs) deviennent une variable du modèle.
    3. Tendance : la saison précédente (N-1) entre aussi dans le modèle, via la progression entre N-1 et N.
       La saison N-1 est ignorée si c'était la saison rookie du joueur (un rookie progresse souvent pour de bon).
"""

import nflreadpy as nfl
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

from historique import POSITIONS, points_par_match

MATCHS_SAISON = 17
MATCHS_MINIMUM_CIBLE = 4  # saison à prédire : au moins 4 matchs pour que la « bonne réponse » ait un sens


def stats_hebdo(saisons, bareme):
    """Stats nflverse match par match (saison régulière, QB/RB/WR/TE), avec les points au barème de la ligue."""
    stats = nfl.load_player_stats(list(saisons), summary_level="week").to_pandas()
    stats = stats[(stats["season_type"] == "REG") & stats["position"].isin(POSITIONS)].copy()
    stats["points"] = points_par_match(stats, bareme)
    return stats


def parametres_shrinkage(hebdo):
    """Moyenne et k de chaque position, estimés sur les saisons fournies (match par match).

    - variance d'un match à l'autre : à quel point les points d'un même joueur varient d'un match au suivant ;
    - variance du vrai niveau : à quel point les joueurs diffèrent vraiment entre eux, une fois retiré le bruit
      dû au petit nombre de matchs ;
    - k = la première divisée par la seconde : le nombre de matchs à partir duquel la moyenne d'un joueur
      est aussi fiable que la moyenne de sa position.
    """
    saison = (hebdo.groupby(["player_id", "season", "position"])["points"]
              .agg(moyenne="mean", variance="var", matchs="count").reset_index())
    lignes = []
    for pos in POSITIONS:
        d = saison[(saison["position"] == pos) & (saison["matchs"] >= 2)]
        variance_match = np.average(d["variance"], weights=d["matchs"] - 1)
        moyenne = np.average(d["moyenne"], weights=d["matchs"])
        variance_totale = np.average((d["moyenne"] - moyenne) ** 2, weights=d["matchs"])
        variance_niveau = variance_totale - np.average(variance_match / d["matchs"], weights=d["matchs"])
        lignes.append({"position": pos, "moyenne": moyenne, "ecart_type_match": variance_match ** 0.5,
                       "ecart_type_niveau": variance_niveau ** 0.5, "k": variance_match / variance_niveau})
    return pd.DataFrame(lignes).set_index("position")


def ppm_ajuste(ppm, matchs, position, parametres):
    """Points par match ramenés vers la moyenne de la position, selon le nombre de matchs joués."""
    k = position.map(parametres["k"])
    moyenne = position.map(parametres["moyenne"])
    return (matchs * ppm + k * moyenne) / (matchs + k)


def ajouter_saison_precedente(donnees, historique, parametres, colonne_saison, saison_debut_carriere):
    """Ajoute la tendance (ppm ajusté de N moins celui de N-1) et l'indicateur « pas de saison N-1 utilisable ».

    colonne_saison : colonne qui contient la saison N de chaque ligne.
    saison_debut_carriere : Series player_id -> première saison NFL (pour écarter la saison rookie en N-1).
    """
    precedente = historique[["player_id", "saison", "matchs", "points_par_match"]].rename(columns={
        "saison": colonne_saison, "matchs": "matchs_prec", "points_par_match": "ppm_prec"})
    precedente[colonne_saison] += 1
    d = donnees.merge(precedente, on=["player_id", colonne_saison], how="left")
    rookie = (d[colonne_saison] - 1) == d["player_id"].map(saison_debut_carriere)
    utilisable = d["ppm_prec"].notna() & ~rookie
    ppm_prec = ppm_ajuste(d["ppm_prec"].fillna(0), d["matchs_prec"].fillna(0), d["position"], parametres)
    d["tendance"] = np.where(utilisable, d["ppm_ajuste"] - ppm_prec, 0.0)
    d["sans_saison_prec"] = (~utilisable).astype(float)
    return d


def variables(donnees, tendance=None):
    """Entrées du modèle : âge, ppm ajusté, matchs joués (sur 17), tendance, position en 0/1.

    tendance=None : la tendance est utilisée si les données la contiennent (voir ajouter_saison_precedente).
    """
    if tendance is None:
        tendance = "tendance" in donnees.columns
    colonnes = ["age_avant", "ppm_ajuste", "matchs_17"] + (["tendance", "sans_saison_prec"] if tendance else [])
    x = donnees[colonnes].copy()
    for pos in POSITIONS:
        x[f"est_{pos}"] = (donnees["position"] == pos).astype(float)
    return x


def paires_saisons(historique, parametres, saison_debut_carriere=None):
    """Exemples « saison N → saison N+1 » : au moins 1 match en N (le shrinkage gère les petits échantillons),
    au moins 4 matchs en N+1 (la saison à prédire)."""
    avant = historique[["player_id", "saison", "age", "matchs", "points_par_match"]].rename(columns={
        "age": "age_avant", "matchs": "matchs_avant", "points_par_match": "ppm_avant"})
    avant["saison"] += 1
    paires = avant.merge(historique[["player_id", "saison", "nom", "position", "matchs", "points_par_match"]],
                         on=["player_id", "saison"]).rename(columns={"points_par_match": "ppm_cible"})
    paires = paires[paires["matchs"] >= MATCHS_MINIMUM_CIBLE].copy()
    paires["ppm_ajuste"] = ppm_ajuste(paires["ppm_avant"], paires["matchs_avant"], paires["position"], parametres)
    paires["matchs_17"] = paires["matchs_avant"]  # saisons complètes : déjà sur 17 matchs
    if saison_debut_carriere is not None:
        paires["saison_avant"] = paires["saison"] - 1
        paires = ajouter_saison_precedente(paires, historique, parametres, "saison_avant", saison_debut_carriere)
    return paires


def entrainer(paires, tendance=None):
    """Régression linéaire (les 4 colonnes de position jouent le rôle de constante)."""
    return LinearRegression(fit_intercept=False).fit(variables(paires, tendance), paires["ppm_cible"])


def debut_carriere(joueurs_sleeper, saison_en_cours):
    """Première saison NFL de chaque joueur, d'après ses années d'expérience dans Sleeper."""
    return pd.Series({pid: saison_en_cours - (j.get("years_exp") or 0) for pid, j in joueurs_sleeper.items()})
