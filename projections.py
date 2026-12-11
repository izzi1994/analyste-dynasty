"""Projection des points de chaque joueur de la ligue pour la semaine à venir (OPT-01).

À ne pas confondre avec projection.py (US-10), qui projette les points par match de la saison suivante.

Utilisation :
    python projections.py
    → data/processed/projections_semaine.csv  (une ligne par joueur : projection de la semaine à venir)
    → affiche l'erreur de la méthode sur les semaines passées, par position, face à la base naïve, l'erreur selon
      le poids de la forme récente, et les projections des joueurs d'izzi

Entrée : data/processed/war_hebdo.csv (war.py, WAR-03 et WAR-04) : points au barème de la ligue et statut de
chaque joueur à chaque semaine. Seules les semaines « joué » comptent : les semaines « bye » et « absent » sont
ignorées (ni 0 point, ni match), un joueur blessé deux semaines garde donc ses 3 derniers matchs réels.

Méthode, pour un joueur et la semaine à projeter t (avec seulement les matchs joués avant t) :
    moyenne saison     = moyenne des points de tous ses matchs joués avant t
    moyenne récente    = moyenne de ses 3 derniers matchs joués avant t (moins s'il en a moins de 3)
    projection         = POIDS_RECENT × moyenne récente + (1 − POIDS_RECENT) × moyenne saison
    base naïve         = moyenne saison seule (POIDS_RECENT = 0)

Test sur les semaines passées : chaque semaine t de 2 à la dernière est projetée avec les seules semaines 1 à t−1,
comme on l'aurait fait en temps réel, puis comparée aux points réels des joueurs qui ont joué la semaine t. Erreur
= écart absolu moyen (MAE), en points. L'évaluation porte sur les joueurs des rosters de la ligue (ceux qu'on
aligne) ; les agents libres, souvent remplaçants à 0 ou 2 points, rendraient l'erreur artificiellement faible.

Choix du poids (POIDS_RECENT = 0,1) : sur les semaines 2 à 13, l'erreur augmente régulièrement avec le poids de la
forme récente ; la moyenne saison seule est la meilleure, de très peu devant 0,1. Les 3 derniers matchs sont surtout
du bruit (l'écart-type d'un score de semaine est d'environ 7 points) : même quand la forme récente s'écarte de plus
de 5 points de la moyenne saison, suivre la forme fait plus d'erreur que l'ignorer. On garde une petite part de
forme (0,1) pour la combinaison demandée, à un coût quasi nul (+0,01 point) ; le tableau des poids est affiché à
chaque exécution pour revoir ce choix quand la saison avance.

Limites : la projection ne sait pas si le joueur jouera (blessure, bye) : la colonne absent_derniere_semaine le
signale. Elle ignore l'adversaire, le rôle et les coéquipiers blessés. Un joueur avec 1 ou 2 matchs a une moyenne
saison égale à sa moyenne récente, très instable.
"""

from pathlib import Path

import numpy as np
import pandas as pd

from rapport import MOI, POSITIONS
from war import SORTIE as WAR_HEBDO

SORTIE = Path("data/processed/projections_semaine.csv")
POIDS_RECENT = 0.1  # part de la moyenne des 3 derniers matchs ; le reste va à la moyenne saison
DERNIERS_MATCHS = 3
POIDS_TESTES = [0.0, 0.1, 0.2, 0.3, 0.5, 0.7, 1.0]
AGENTS_LIBRES = "agent libre"


def moyennes_avant(joues: pd.DataFrame, semaine: int) -> pd.DataFrame:
    """Moyenne saison, moyenne des DERNIERS_MATCHS derniers matchs et nombre de matchs de chaque joueur, avec les
    seuls matchs joués avant `semaine`."""
    passe = joues[joues["semaine"] < semaine].sort_values("semaine")
    par_joueur = passe.groupby("nom")["points"]
    return pd.DataFrame({
        "matchs": par_joueur.size(),
        "moy_saison": par_joueur.mean(),
        "moy_recente": passe.groupby("nom").tail(DERNIERS_MATCHS).groupby("nom")["points"].mean(),
    })


def projeter(moyennes: pd.DataFrame, poids: float = POIDS_RECENT) -> pd.Series:
    return poids * moyennes["moy_recente"] + (1 - poids) * moyennes["moy_saison"]


def test_passe(joues: pd.DataFrame) -> pd.DataFrame:
    """Une ligne par joueur qui a joué une semaine t ≥ 2 : ses moyennes d'avant t et ses points réels de t."""
    lignes = []
    for semaine in sorted(joues["semaine"].unique())[1:]:
        reels = joues[joues["semaine"] == semaine].set_index("nom")[["points", "position", "equipe_fantasy"]]
        lignes.append(moyennes_avant(joues, semaine).join(reels, how="inner").assign(semaine=semaine))
    return pd.concat(lignes).reset_index()


def erreur(test: pd.DataFrame, poids: float) -> float:
    return float((test["points"] - projeter(test, poids)).abs().mean())


def main():
    hebdo = pd.read_csv(WAR_HEBDO)
    joues = hebdo[hebdo["statut"] == "joué"]
    derniere = int(hebdo["semaine"].max())

    # 1. Test sur les semaines passées, joueurs des rosters.
    test = test_passe(joues)
    test = test[test["equipe_fantasy"] != AGENTS_LIBRES]
    lignes = []
    for position, groupe in [*test.groupby("position")] + [("Toutes", test)]:
        methode, naive = erreur(groupe, POIDS_RECENT), erreur(groupe, 0.0)
        lignes.append({"position": position, "projections": len(groupe), "erreur_methode": methode,
                       "erreur_naive": naive, "difference": methode - naive})
    bilan = pd.DataFrame(lignes).set_index("position").reindex(POSITIONS + ["Toutes"])
    print(f"Test sur les semaines 2 à {derniere} (chaque semaine projetée avec les semaines d'avant), joueurs des "
          f"rosters, matchs joués.\nErreur absolue moyenne en points, méthode ({POIDS_RECENT:.0%} forme récente) "
          f"face à la base naïve (moyenne saison seule) :\n")
    print(bilan.round(2).to_string())

    print("\nErreur selon le poids de la moyenne des 3 derniers matchs (toutes positions) :")
    print(pd.DataFrame({"poids_recent": POIDS_TESTES,
                        "erreur": [erreur(test, p) for p in POIDS_TESTES]}).round(3).to_string(index=False))
    ecart = test[(test["moy_recente"] - test["moy_saison"]).abs() > 5]
    print(f"\nQuand la forme récente s'écarte de plus de 5 points de la moyenne saison ({len(ecart)} cas) : "
          f"erreur {erreur(ecart, 0.0):.2f} avec la moyenne saison seule, {erreur(ecart, 1.0):.2f} avec la forme "
          f"récente seule.")

    # 2. Projection de la semaine à venir, avec toutes les semaines jouées.
    a_venir = derniere + 1
    projections = moyennes_avant(joues, a_venir)
    projections["projection"] = projeter(projections)
    infos = (hebdo.sort_values("semaine").groupby("nom")
             [["sleeper_id", "position", "equipe_nfl", "equipe_fantasy", "statut"]].last())
    projections = projections.join(infos)
    projections["absent_derniere_semaine"] = projections["statut"] == "absent"
    projections = (projections.reset_index()
                   .assign(semaine=a_venir, sleeper_id=lambda d: d["sleeper_id"].astype("Int64"))
                   .sort_values("projection", ascending=False)
                   [["semaine", "sleeper_id", "nom", "position", "equipe_nfl", "equipe_fantasy", "matchs",
                     "moy_saison", "moy_recente", "projection", "absent_derniere_semaine"]])
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    projections.round(2).to_csv(SORTIE, index=False, encoding="utf-8")

    moi = projections[projections["equipe_fantasy"].str.endswith(f"({MOI})")]
    print(f"\nProjections de la semaine {a_venir}, joueurs d'{MOI} :")
    print(moi.drop(columns=["semaine", "sleeper_id", "equipe_fantasy"]).round(1).to_string(index=False))
    print(f"\n{len(projections)} joueurs projetés ({(projections['equipe_fantasy'] != AGENTS_LIBRES).sum()} dans "
          f"les rosters) → {SORTIE}")


if __name__ == "__main__":
    main()
