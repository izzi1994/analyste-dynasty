"""Projection des points de chaque joueur de la ligue pour la semaine à venir (OPT-01), et son écart-type (OPT-06).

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

Écart-type hebdomadaire de chaque joueur (OPT-06, pour le mode « victoire max » de l'optimiseur) :
    variance de position = variance intra-joueur poolée des joueurs des rosters de cette position
                           (Σ (n−1)·s² / Σ (n−1), joueurs avec au moins 2 matchs) : la dispersion d'un joueur
                           autour de sa propre moyenne, pas l'écart entre bons et mauvais joueurs de la position
    variance du joueur   = ((n − 1) · s² + K · variance de position) / ((n − 1) + K)
    écart-type           = √(variance du joueur)
avec s² la variance de ses n matchs joués (0 s'il n'en a qu'un) : un joueur avec peu de matchs reste près de sa
position. K = PSEUDO_MATCHS = 8 : sur les semaines 4 à 13, la log-vraisemblance normale de l'écart réel entre
points et projection (joueurs des rosters) forme un plateau de 8 à 20 (−3,395 à −3,394, contre −3,485 avec 1) ;
8 est la plus petite valeur du plateau, celle qui garde le plus de l'écart-type propre du joueur. La variance
propre d'un joueur sur une douzaine de matchs prédit mal sa variance future : il faut emprunter beaucoup à la
position. Le tableau est réaffiché à chaque exécution. Les écarts-types par position vont
dans data/processed/ecarts_types_positions.csv (pour les joueurs sans aucun match).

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
SORTIE_POSITIONS = Path("data/processed/ecarts_types_positions.csv")
PSEUDO_MATCHS = 8  # poids (en matchs) de la variance de position dans l'écart-type d'un joueur
PSEUDO_TESTES = [1, 2, 4, 6, 8, 12, 20, 50]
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


def variance_position(joues: pd.DataFrame) -> pd.Series:
    """Variance intra-joueur poolée par position : Σ (n−1)·s² / Σ (n−1) sur les joueurs d'au moins 2 matchs."""
    par_joueur = joues.groupby(["position", "nom"])["points"]
    n, variance = par_joueur.size(), par_joueur.var(ddof=1)
    garde = n >= 2
    ddl = (n[garde] - 1).groupby("position").sum()
    return (variance[garde] * (n[garde] - 1)).groupby("position").sum() / ddl


def ecarts_types_avant(joues: pd.DataFrame, rosters: pd.DataFrame, semaine: int,
                       pseudo: float = PSEUDO_MATCHS) -> tuple[pd.Series, pd.Series]:
    """Écart-type hebdomadaire de chaque joueur (rétréci vers sa position) et écart-type de chaque position, avec
    les seuls matchs joués avant `semaine`. La variance de position vient des joueurs des rosters."""
    var_position = variance_position(rosters[rosters["semaine"] < semaine])
    passe = joues[joues["semaine"] < semaine]
    par_joueur = passe.groupby("nom")
    ddl = par_joueur.size() - 1
    variance = par_joueur["points"].var(ddof=1).fillna(0.0)
    vp = par_joueur["position"].last().map(var_position)
    return np.sqrt((ddl * variance + pseudo * vp) / (ddl + pseudo)), np.sqrt(var_position)


def vraisemblance(joues: pd.DataFrame, rosters: pd.DataFrame, pseudo: float) -> tuple[float, float]:
    """Log-vraisemblance normale moyenne des points réels (joueurs des rosters, semaines 4 et suivantes) sachant
    projection et écart-type d'avant la semaine, et part des matchs à moins d'un écart-type de la projection."""
    lv, dedans = [], []
    for semaine in sorted(rosters["semaine"].unique()):
        if semaine < 4:
            continue
        m = moyennes_avant(joues, semaine)
        sigma = ecarts_types_avant(joues, rosters, semaine, pseudo)[0]
        reels = rosters[rosters["semaine"] == semaine].set_index("nom")["points"]
        t = pd.DataFrame({"points": reels, "projection": projeter(m), "sigma": sigma}).dropna()
        t = t[t["sigma"] > 0]
        z = (t["points"] - t["projection"]) / t["sigma"]
        lv += list(-np.log(t["sigma"] * np.sqrt(2 * np.pi)) - z ** 2 / 2)
        dedans += list(z.abs() < 1)
    return float(np.mean(lv)), float(np.mean(dedans))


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

    rosters = joues[joues["equipe_fantasy"] != AGENTS_LIBRES]
    print(f"\nÉcart-type hebdomadaire (OPT-06) : poids de la variance de position, en pseudo-matchs. Semaines 4 à "
          f"{derniere}, joueurs des rosters ; une part à moins d'un écart-type proche de 68 % = bien calibré :")
    print(pd.DataFrame([{"pseudo_matchs": k, **dict(zip(["log_vraisemblance", "part_a_1_sigma"],
                                                         vraisemblance(joues, rosters, k)))}
                        for k in PSEUDO_TESTES]).round(3).to_string(index=False))

    # 2. Projection de la semaine à venir, avec toutes les semaines jouées.
    a_venir = derniere + 1
    projections = moyennes_avant(joues, a_venir)
    projections["projection"] = projeter(projections)
    projections["ecart_type"], ecart_type_position = ecarts_types_avant(joues, rosters, a_venir)
    infos = (hebdo.sort_values("semaine").groupby("nom")
             [["sleeper_id", "position", "equipe_nfl", "equipe_fantasy", "statut"]].last())
    projections = projections.join(infos)
    projections["absent_derniere_semaine"] = projections["statut"] == "absent"
    projections = (projections.reset_index()
                   .assign(semaine=a_venir, sleeper_id=lambda d: d["sleeper_id"].astype("Int64"))
                   .sort_values("projection", ascending=False)
                   [["semaine", "sleeper_id", "nom", "position", "equipe_nfl", "equipe_fantasy", "matchs",
                     "moy_saison", "moy_recente", "projection", "ecart_type", "absent_derniere_semaine"]])
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    projections.round(2).to_csv(SORTIE, index=False, encoding="utf-8")
    ecart_type_position.rename("ecart_type").round(2).to_csv(SORTIE_POSITIONS, index_label="position")
    print(f"\nÉcart-type hebdomadaire par position (variance intra-joueur poolée) : "
          + ", ".join(f"{p} {v:.1f}" for p, v in ecart_type_position.items()) + f" → {SORTIE_POSITIONS}")

    moi = projections[projections["equipe_fantasy"].str.endswith(f"({MOI})")]
    print(f"\nProjections de la semaine {a_venir}, joueurs d'{MOI} :")
    print(moi.drop(columns=["semaine", "sleeper_id", "equipe_fantasy"]).round(1).to_string(index=False))
    print(f"\n{len(projections)} joueurs projetés ({(projections['equipe_fantasy'] != AGENTS_LIBRES).sum()} dans "
          f"les rosters) → {SORTIE}")


if __name__ == "__main__":
    main()
