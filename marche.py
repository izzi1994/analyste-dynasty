"""Valeur de marché des joueurs : consensus dynasty Superflex de FantasyPros (via nflverse).

Le classement « dynasty-op » de FantasyPros agrège les rangs de nombreux experts pour une ligue Superflex
(« OP » = offensive player, une case où l'on peut aligner un QB). nflverse le publie chaque semaine.
"""

import nflreadpy as nfl
import numpy as np
import pandas as pd
import polars as pl


def consensus_dynasty():
    """Rang moyen des experts (ecr) de chaque joueur, avec son player_id Sleeper et la date du classement."""
    rangs = nfl.load_ff_rankings("all").filter(pl.col("page_type") == "dynasty-op").to_pandas()
    rangs = rangs[rangs["scrape_date"] == rangs["scrape_date"].max()]
    ids = nfl.load_ff_playerids().to_pandas()[["fantasypros_id", "sleeper_id"]].dropna()
    ids["fantasypros_id"] = ids["fantasypros_id"].astype(str).str.replace(r"\.0$", "", regex=True)
    ids["sleeper_id"] = ids["sleeper_id"].astype("int64").astype(str)
    rangs["id"] = rangs["id"].astype(str)
    rangs = rangs.merge(ids, left_on="id", right_on="fantasypros_id")
    return (rangs.rename(columns={"sleeper_id": "player_id"})[["player_id", "ecr", "scrape_date"]]
            .sort_values("ecr").drop_duplicates("player_id"))


def valeur_marche(ecr, valeurs_modele):
    """Convertit un rang de marché en valeur, sur la même échelle que notre modèle.

    Le n-ième joueur du marché reçoit la n-ième plus grande valeur de notre modèle : les deux valeurs ont
    ainsi exactement la même distribution, et on peut les mélanger sans qu'une échelle écrase l'autre.
    """
    echelle = np.sort(valeurs_modele.dropna().to_numpy())[::-1]
    rang = ecr.rank(method="first")
    return rang.map(lambda r: echelle[int(r) - 1] if pd.notna(r) and int(r) <= len(echelle) else 0.0
                    ).where(ecr.notna())


def valeur_mixte(valeur_modele, valeur_marche, alpha):
    """alpha × notre valeur + (1 − alpha) × valeur marché ; si l'une manque, on prend l'autre."""
    mixte = alpha * valeur_modele + (1 - alpha) * valeur_marche
    return mixte.fillna(valeur_modele).fillna(valeur_marche)
