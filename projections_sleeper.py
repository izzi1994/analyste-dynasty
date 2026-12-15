"""Projections Sleeper de la semaine, recalculées au barème de la ligue (OPT-08).

Utilisé par projections.py (comparaison avec la projection maison), optimiseur.py (projection de la semaine à
venir, lue en direct) et backtest_optimiseur.py (projections des semaines passées).

Source : https://api.sleeper.app/projections/nfl/<saison>/<semaine> (adresse non documentée officiellement, celle
qu'utilise l'application Sleeper ; projections fournies par Rotowire). Chaque joueur a ses statistiques projetées
(cibles, réceptions, verges, touchés, bonus…) ; ses points = Σ règle du barème × statistique projetée, avec les
règles de la ligue (data/clean/ligue.parquet). Les clés des statistiques Sleeper sont celles du barème : toutes
les règles comptent, y compris celles que nflverse ne permet pas de calculer (bonus de réception des TE, etc.).

Cache : data/raw/projections_sleeper/<saison>_S<semaine>.json. Une semaine passée est lue dans le cache ; la
semaine à venir est toujours retéléchargée (les projections bougent jusqu'au coup d'envoi : blessures, inactifs).

Fuite d'information du futur (semaines passées) : Sleeper garde la dernière version d'avant les matchs, mais
l'horodatage (updated_at) est postérieur d'environ 35 h au coup d'envoi. Vérifié en semaine 14 de 2026 : les
projections téléchargées le lendemain des matchs ont la même erreur que celles des semaines 2 à 13 (5,5 contre
5,4 points), les matchs de plus de 31 points étaient projetés à 18 en moyenne, les matchs à 0 point à 3,8 : pas de
recalage sur les résultats. Elles tiennent déjà compte des inactifs du jour de match (information publiée avant le
coup d'envoi).
"""

import json
import time
from pathlib import Path

import pandas as pd
import requests

from contexte import Chemin

URL = "https://api.sleeper.app/projections/nfl/{saison}/{semaine}"
CACHE = Path(__file__).parent / "data" / "raw" / "projections_sleeper"  # commun à toutes les ligues (barème appliqué après)
POSITIONS_SLEEPER = ["QB", "RB", "WR", "TE", "K", "DEF"]  # K et DEF pour les ligues qui en alignent
LIGUE = Chemin("clean/ligue.parquet")  # barème de la ligue courante


def bareme() -> dict[str, float]:
    """Règles de pointage de la ligue (clé Sleeper → points par unité), toutes, sans filtre nflverse."""
    ligue = pd.read_parquet(LIGUE)
    return {c.removeprefix("scoring_settings."): float(ligue[c].iloc[0])
            for c in ligue.columns if c.startswith("scoring_settings.") and pd.notna(ligue[c].iloc[0])}


def telecharger(saison: int, semaine: int, rafraichir: bool = False) -> list[dict]:
    """Projections brutes d'une semaine : depuis le cache, sauf si rafraichir ou absent du cache."""
    chemin = CACHE / f"{saison}_S{semaine:02d}.json"
    if chemin.exists() and not rafraichir:
        return json.loads(chemin.read_text())
    reponse = requests.get(URL.format(saison=saison, semaine=semaine), timeout=20,
                           params={"season_type": "regular", "position[]": POSITIONS_SLEEPER})
    reponse.raise_for_status()
    donnees = reponse.json()
    CACHE.mkdir(parents=True, exist_ok=True)
    chemin.write_text(json.dumps(donnees))
    return donnees


def points_projetes(saison: int, semaine: int, rafraichir: bool = False,
                    regles: dict[str, float] | None = None) -> pd.Series:
    """sleeper_id → points projetés par Sleeper pour la semaine, au barème de la ligue. Un joueur sans
    statistiques projetées (pas de match, blessé…) vaut 0 s'il est listé."""
    regles = bareme() if regles is None else regles
    points = {}
    for ligne in telecharger(saison, semaine, rafraichir):
        stats = ligne.get("stats") or {}
        points[str(ligne["player_id"])] = sum(regles.get(cle, 0.0) * valeur for cle, valeur in stats.items()
                                              if isinstance(valeur, (int, float)))
    return pd.Series(points, name="projection_sleeper", dtype=float)


def statuts_blessure(saison: int, semaine: int, rafraichir: bool = False) -> pd.Series:
    """sleeper_id → statut de blessure Sleeper (injury_status : Out, Questionable…, "" si aucun), lu dans le même
    téléchargement que les points (objet player de chaque ligne). Les projections sont relues à chaque calcul de
    l'optimiseur : le statut est donc plus frais que celui de la base des joueurs, téléchargée une fois par jour
    (DEP-04)."""
    statuts = {str(ligne["player_id"]): (ligne["player"].get("injury_status") or "")
               for ligne in telecharger(saison, semaine, rafraichir) if isinstance(ligne.get("player"), dict)}
    return pd.Series(statuts, name="blessure", dtype=object)


def age_cache(saison: int, semaine: int) -> float | None:
    """Âge du fichier en cache, en heures (None s'il n'existe pas)."""
    chemin = CACHE / f"{saison}_S{semaine:02d}.json"
    return (time.time() - chemin.stat().st_mtime) / 3600 if chemin.exists() else None
