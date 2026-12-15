"""Recharge les données de la saison en cours depuis les API et recalcule le WAR et les projections (DEP-02).

Utilisation :
    python donnees_saison.py        # affiche le temps de chaque étape
    dans app_war.py : donnees_saison(), mise en cache une heure (st.cache_data(ttl=3600))

Deux sortes de données :
- les saisons passées changent rarement : data/historique.parquet est versionné dans le dépôt (python historique.py
  pour le refaire) ;
Ligue : celle du contexte (contexte.py) ; sans contexte, celle d'izzi, dans data/. Une autre ligue écrit dans
data/ligues/<league_id>/.

- la saison en cours change chaque semaine : rien n'est versionné, tout est refait ici, dans l'ordre de la chaîne
  du README. Les fichiers intermédiaires sont écrits dans data/ comme quand on lance les scripts un par un : dans le
  cloud, ce disque est temporaire, et il est refait à chaque démarrage.

Étapes :
    1. collecte          ligue, gérants, rosters, alignements (API Sleeper) et base des joueurs NFL (cache 24 h)
    2. collecte_saison   points de chaque semaine jouée (matchups) et transactions
    3. nettoyage         data/clean/*.parquet (le barème de la ligue y est lu)
       historique        saisons passées au barème de la ligue : versionné pour celle d'izzi, calculé une fois
                         pour une autre ligue (multi-utilisateur, contexte.py)
    4. war_distributions moyenne et écart-type des scores d'équipe de chaque semaine (sans le graphique PNG)
    5. war_references    titulaire moyen et remplaçant de chaque position (stats nflverse)
    6. war               WAR de chaque joueur et de chaque semaine → data/processed/war_hebdo.csv
    7. projections       projections de la semaine à venir (maison et Sleeper), sans le test sur les semaines
                         passées → data/processed/projections_semaine.csv, lus par l'optimiseur
"""

import io
import time
from contextlib import redirect_stdout
from datetime import datetime, timezone

import pandas as pd

import collecte
import collecte_saison
import historique
import nettoyage
import projections
import war
import war_distributions
import war_references


def historique_de_la_ligue():
    """Saisons passées au barème de la ligue. Celui d'izzi est versionné (data/historique.parquet) ; pour une autre
    ligue, il est calculé une fois (4 saisons nflverse) dans data/ligues/<league_id>/historique.parquet."""
    if not historique.FICHIER_SORTIE.exists():
        historique.main()


def projections_semaine():
    hebdo = pd.read_csv(projections.WAR_HEBDO)
    projections.enregistrer(*projections.projections_a_venir(hebdo))


ETAPES = [
    ("collecte", collecte.main),
    ("collecte_saison", collecte_saison.main),
    ("nettoyage", nettoyage.main),
    ("historique", historique_de_la_ligue),
    ("war_distributions", lambda: war_distributions.main(avec_graphique=False)),
    ("war_references", war_references.main),
    ("war", war.main),
    ("projections", projections_semaine),
]


def preparer(bavard: bool = False) -> dict:
    """Lance les étapes dans l'ordre. Rend l'heure de fin et la durée de chaque étape (en secondes).
    bavard=False : les messages des scripts sont avalés (ils restent dans le journal si bavard=True)."""
    durees = {}
    for nom, etape in ETAPES:
        debut = time.perf_counter()
        if bavard:
            etape()
        else:
            with redirect_stdout(io.StringIO()):
                etape()
        durees[nom] = time.perf_counter() - debut
    return {"maj": datetime.now(timezone.utc), "durees": durees}  # en UTC : l'application l'affiche en heure de l'Est


def main():
    r = preparer()
    for nom, duree in r["durees"].items():
        print(f"  {nom:<18} {duree:6.1f} s")
    print(f"  {'total':<18} {sum(r['durees'].values()):6.1f} s")


if __name__ == "__main__":
    main()
