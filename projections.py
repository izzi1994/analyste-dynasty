"""Projection des points de chaque joueur de la ligue pour la semaine à venir (OPT-01), son écart-type (OPT-06),
et la projection Sleeper qui la remplace (OPT-08).

Depuis OPT-08, la projection utilisée par l'optimiseur est celle de Sleeper (Rotowire), recalculée au barème de la
ligue (projections_sleeper.py) : sur les semaines 2 à 13 de 2026, son erreur moyenne est de 5,01 points contre 5,29
pour la projection maison décrite ci-dessous, meilleure à chaque position (QB 5,75 contre 6,71), et l'optimiseur
qui l'utilise bat les vrais choix d'izzi dans le backtest d'OPT-07 (+22,7 points, 10-2 au lieu de 9-3) alors que
la projection maison perdait 38,8 points. Elle suit ce qu'aucune moyenne de points passés ne voit : actualité,
rôle, inactifs. Mélanger les deux n'apporte rien (5,00 avec 75 % Sleeper). La projection maison reste calculée,
affichée en comparaison et utilisée en secours (Sleeper injoignable, joueur absent des projections Sleeper) ; les
écarts-types restent ceux de la projection maison (Sleeper n'en donne pas).

À ne pas confondre avec projection.py (US-10), qui projette les points par match de la saison suivante.

Utilisation :
    python projections.py
    → data/processed/projections_semaine.csv  (une ligne par joueur : projection maison, projection Sleeper, et
      projection retenue = Sleeper si disponible, sinon maison ; colonne source)
    → affiche l'erreur de la méthode sur les semaines passées, par position, avec et sans a priori et face à la base
      naïve, l'erreur selon le poids de l'a priori et de la forme récente, et les projections des joueurs d'izzi

Entrées : data/historique.parquet (historique.py : points par match des saisons précédentes) et
data/processed/war_hebdo.csv (war.py, WAR-03 et WAR-04) : points au barème de la ligue et statut de
chaque joueur à chaque semaine. Seules les semaines « joué » comptent : les semaines « bye » et « absent » sont
ignorées (ni 0 point, ni match), un joueur blessé deux semaines garde donc ses 3 derniers matchs réels.

Méthode, pour un joueur et la semaine à projeter t (avec seulement les matchs joués avant t) :
    moyenne saison     = moyenne des points de tous ses matchs joués avant t
    moyenne récente    = moyenne de ses 3 derniers matchs joués avant t (moins s'il en a moins de 3)
    forme              = POIDS_RECENT × moyenne récente + (1 − POIDS_RECENT) × moyenne saison
    a priori           = ses points par match de la saison précédente (data/historique.parquet) s'il y a
                         joué au moins MIN_MATCHS_A_PRIORI matchs, + la prime de 2e année si c'était sa saison de
                         recrue ; sinon (recrue, retour de blessure) le QUANTILE_RECRUE (25e percentile) des points
                         par match de sa position cette saison-là
    k                  = A_PRIORI_MATCHS (3), × FACTEUR_CHANGEMENT (2/3, donc 2) s'il a changé d'équipe NFL
                         depuis la saison précédente (équipe de son dernier match joué)
    projection         = (n × forme + k × a priori) / (n + k),  n = matchs joués
    base naïve         = moyenne saison seule (POIDS_RECENT = 0, sans a priori)

A priori de la saison précédente (amélioration après le backtest d'OPT-07, qui perdait le plus en début de
saison, quand la projection repose sur 1 à 3 matchs) : il compte pour A_PRIORI_MATCHS = 3 matchs, et pèse donc
75 % en semaine 2, 50 % en semaine 4, 20 % après 12 matchs. Sur les semaines 2 à 13, l'erreur moyenne passe de
5,59 à 5,28 points (de 6,14 à 5,38 sur les semaines 2 à 5, de 5,29 à 5,23 ensuite), et baisse à chaque position.
Le choix est stable : 5,28 à 5,29 pour 2 à 4 matchs d'a priori, 5,27 à 5,30 pour un quantile des recrues de 10 %
à 50 %, 5,28 à 5,29 pour un minimum de 1 à 8 matchs la saison précédente. Il est fait sur l'erreur de toute la
ligue, pas sur le backtest d'izzi (12 semaines, une ou deux décisions serrées par semaine : trop bruité pour
choisir un réglage). Pas de fuite : la saison précédente est connue avant la saison.

2e année et changement d'équipe, mesurés sur les paires de saisons 2022→2023 à 2024→2025 de l'historique
(résidu = points par match réels − prévision linéaire par position faite sur les autres joueurs), puis vérifiés
sur 2026 :
- 2e année (168 paires) : +0,86 pt par match de mieux que prévu (± 0,28), plus chez les RB (+2,1) ; la médiane
  n'est que de +0,54 : quelques gros bonds tirent la moyenne. En 2026 aussi, les joueurs de 2e année battaient
  leur projection de 0,74 pt en moyenne mais avec une médiane négative. La prime (recalculée sur l'historique à
  chaque exécution, jamais réglée sur 2026) réduit ce biais à 0,39 et l'erreur quadratique (6,54 → 6,51), qui vise
  la moyenne, c'est-à-dire les points espérés que l'optimiseur additionne. L'erreur absolue, qui vise la médiane,
  monte un peu (4,84 → 4,88). Faire moins confiance à la saison recrue (k de 0 à 2) empire l'erreur.
- changement d'équipe (289 paires) : 1,2 pt par match de moins que prévu, pas de plus : l'idée qu'un joueur
  recruté s'épanouit dans sa nouvelle équipe n'est pas confirmée (des vétérans libérés pèsent dans le groupe).
  Mais sa saison précédente prédit moins bien la suivante (corrélation 0,65 contre 0,83) : son a priori pèse
  2 matchs au lieu de 3. En 2026, ces joueurs ne sont pas biaisés (−0,06) : pas de malus ; le poids de 2 matchs
  réduit un peu leur erreur (RMSE 6,70 → 6,69), 1 ou 0 match l'augmente.
Ces deux ajustements ne changent aucun alignement d'izzi dans le backtest d'OPT-07. Piste écartée : corriger la
projection par le rôle (part des snaps des derniers matchs face à la moyenne saison) augmente l'erreur (5,63 à
5,80) ; comme la forme récente, la part des snaps d'un match à l'autre est surtout du bruit.

Test sur les semaines passées : chaque semaine t de 2 à la dernière est projetée avec les seules semaines 1 à t−1,
comme on l'aurait fait en temps réel, puis comparée aux points réels des joueurs qui ont joué la semaine t. Erreur
= écart absolu moyen (MAE), en points. L'évaluation porte sur les joueurs des rosters de la ligue (ceux qu'on
aligne) ; les agents libres, souvent remplaçants à 0 ou 2 points, rendraient l'erreur artificiellement faible.

Choix du poids (POIDS_RECENT = 0,1, choisi avant l'a priori ; avec lui, 0 et 0,1 donnent 5,282 et 5,284) : sur les semaines 2 à 13, l'erreur augmente régulièrement avec le poids de la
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
points et projection (joueurs des rosters, projection avec a priori) forme un plateau de 8 à 20 (−3,371 à
−3,370, contre −3,456 avec 1) ; 8 est la plus petite valeur du plateau, celle qui garde le plus de l'écart-type
propre du joueur. 69 % des scores tombent alors à moins d'un écart-type de la projection (68 % attendus). La variance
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

from contexte import Chemin
from equipe import charger_joueurs
from projections_sleeper import bareme, points_projetes
from rapport import MOI, POSITIONS
from war import SORTIE as WAR_HEBDO

SORTIE = Chemin("processed/projections_semaine.csv")
SORTIE_POSITIONS = Chemin("processed/ecarts_types_positions.csv")
PSEUDO_MATCHS = 8  # poids (en matchs) de la variance de position dans l'écart-type d'un joueur
PSEUDO_TESTES = [1, 2, 4, 6, 8, 12, 20, 50]
POIDS_RECENT = 0.1  # part de la moyenne des 3 derniers matchs ; le reste va à la moyenne saison
DERNIERS_MATCHS = 3
POIDS_TESTES = [0.0, 0.1, 0.2, 0.3, 0.5, 0.7, 1.0]
AGENTS_LIBRES = "agent libre"
HISTORIQUE = Chemin("historique.parquet")  # data/historique.parquet versionné (DEP-02), ou celui de la ligue
A_PRIORI_MATCHS = 3  # poids (en matchs) de la saison précédente dans la projection
A_PRIORI_TESTES = [0, 1, 2, 3, 4, 6]
MIN_MATCHS_A_PRIORI = 4  # matchs joués la saison précédente pour reprendre ses points par match
QUANTILE_RECRUE = 0.25  # a priori d'un joueur sans saison précédente : ce quantile de sa position
FACTEUR_CHANGEMENT = 2 / 3  # poids de l'a priori d'un joueur qui a changé d'équipe : 3 matchs → 2


def paires_saisons(historique: pd.DataFrame, joueurs_sleeper: dict) -> pd.DataFrame:
    """Une ligne par joueur et par paire de saisons consécutives de l'historique (au moins MIN_MATCHS_A_PRIORI
    matchs chaque saison) : points par match des deux saisons, 2e année ou non, changement d'équipe ou non, et
    résidu = points de la saison suivante − prévision d'un ajustement linéaire par position fait sur les joueurs
    ni en 2e année ni changés d'équipe."""
    saison_courante = int(historique["saison"].max()) + 1
    h = historique[historique["matchs"] >= MIN_MATCHS_A_PRIORI].copy()
    experience = h["player_id"].map(lambda pid: joueurs_sleeper.get(pid, {}).get("years_exp"))
    h["saison_recrue"] = saison_courante - pd.to_numeric(experience, errors="coerce")
    p = h.merge(h, on="player_id", suffixes=("", "_suivante"))
    p = p[p["saison_suivante"] == p["saison"] + 1].copy()
    p["deuxieme_annee"] = p["saison"] == p["saison_recrue"]
    p["change_equipe"] = p["equipe_nfl"] != p["equipe_nfl_suivante"]
    p["residu"] = np.nan
    for _, g in p.groupby("position"):
        ref = g[~g["deuxieme_annee"] & ~g["change_equipe"]]
        pente, origine = np.polyfit(ref["points_par_match"], ref["points_par_match_suivante"], 1)
        p.loc[g.index, "residu"] = g["points_par_match_suivante"] - (origine + pente * g["points_par_match"])
    return p


def a_priori_saison_precedente(hebdo: pd.DataFrame) -> tuple[pd.DataFrame, int, pd.DataFrame]:
    """A priori de chaque joueur de war_hebdo (par nom) : ses points par match de la saison précédente s'il y a joué
    au moins MIN_MATCHS_A_PRIORI matchs (plus la prime de 2e année si c'était sa saison de recrue), sinon le
    QUANTILE_RECRUE de sa position cette saison-là ; et son équipe NFL de la saison précédente.
    Rend aussi la saison précédente et les paires de saisons de l'historique qui mesurent la prime."""
    historique = pd.read_parquet(HISTORIQUE)
    precedente = int(historique["saison"].max())
    joueurs_sleeper = charger_joueurs()
    paires = paires_saisons(historique, joueurs_sleeper)
    prime = float(paires.loc[paires["deuxieme_annee"] & ~paires["change_equipe"], "residu"].mean())
    saison = historique[historique["saison"] == precedente].drop_duplicates("player_id").set_index("player_id")
    joueurs = hebdo.sort_values("semaine").groupby("nom")[["sleeper_id", "position"]].last()
    sleeper_id = joueurs["sleeper_id"].dropna().astype("int64").astype(str).reindex(joueurs.index)
    reelle = sleeper_id.map(saison["matchs"]).fillna(0) >= MIN_MATCHS_A_PRIORI
    deuxieme = reelle & sleeper_id.map(lambda pid: isinstance(pid, str)
                                       and joueurs_sleeper.get(pid, {}).get("years_exp") == 1)
    a_priori = sleeper_id.map(saison["points_par_match"]).where(reelle) + np.where(deuxieme, prime, 0.0)
    recrue = saison.groupby("position")["points_par_match"].quantile(QUANTILE_RECRUE)
    return pd.DataFrame({
        "a_priori": a_priori.fillna(joueurs["position"].map(recrue)),
        "deuxieme_annee": deuxieme.astype(bool),
        "equipe_precedente": sleeper_id.map(saison["equipe_nfl"]).where(reelle),
    }), precedente, paires


def moyennes_avant(joues: pd.DataFrame, semaine: int, a_priori: pd.DataFrame | None = None) -> pd.DataFrame:
    """Moyenne saison, moyenne des DERNIERS_MATCHS derniers matchs et nombre de matchs de chaque joueur, avec les
    seuls matchs joués avant `semaine`. Si l'a priori est fourni (a_priori_saison_precedente), ajoute ses colonnes
    et change_equipe : l'équipe NFL de son dernier match avant `semaine` diffère de celle de la saison
    précédente."""
    passe = joues[joues["semaine"] < semaine].sort_values("semaine")
    par_joueur = passe.groupby("nom")["points"]
    moyennes = pd.DataFrame({
        "matchs": par_joueur.size(),
        "moy_saison": par_joueur.mean(),
        "moy_recente": passe.groupby("nom").tail(DERNIERS_MATCHS).groupby("nom")["points"].mean(),
        "equipe": passe.groupby("nom")["equipe_nfl"].last(),
    })
    if a_priori is None:
        return moyennes
    moyennes = moyennes.join(a_priori)
    moyennes["change_equipe"] = (moyennes["equipe_precedente"].notna()
                                 & (moyennes["equipe"] != moyennes["equipe_precedente"]))
    return moyennes


def projeter(moyennes: pd.DataFrame, poids: float = POIDS_RECENT, k: float = A_PRIORI_MATCHS) -> pd.Series:
    """Forme (moyenne saison et récente), rétrécie vers l'a priori de la saison précédente s'il est dans
    `moyennes` (colonne a_priori), avec un poids de k matchs (k × FACTEUR_CHANGEMENT pour un joueur qui a changé
    d'équipe) ; un joueur sans a priori garde sa forme."""
    forme = poids * moyennes["moy_recente"] + (1 - poids) * moyennes["moy_saison"]
    if "a_priori" not in moyennes or k == 0:
        return forme
    n = moyennes["matchs"]
    k = pd.Series(float(k), moyennes.index).where(~moyennes["change_equipe"].astype(bool), k * FACTEUR_CHANGEMENT)
    return ((n * forme + k * moyennes["a_priori"]) / (n + k)).fillna(forme)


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


def vraisemblance(joues: pd.DataFrame, rosters: pd.DataFrame, pseudo: float,
                  a_priori: pd.Series | None = None) -> tuple[float, float]:
    """Log-vraisemblance normale moyenne des points réels (joueurs des rosters, semaines 4 et suivantes) sachant
    projection et écart-type d'avant la semaine, et part des matchs à moins d'un écart-type de la projection."""
    lv, dedans = [], []
    for semaine in sorted(rosters["semaine"].unique()):
        if semaine < 4:
            continue
        m = moyennes_avant(joues, semaine, a_priori)
        sigma = ecarts_types_avant(joues, rosters, semaine, pseudo)[0]
        reels = rosters[rosters["semaine"] == semaine].set_index("nom")["points"]
        t = pd.DataFrame({"points": reels, "projection": projeter(m), "sigma": sigma}).dropna()
        t = t[t["sigma"] > 0]
        z = (t["points"] - t["projection"]) / t["sigma"]
        lv += list(-np.log(t["sigma"] * np.sqrt(2 * np.pi)) - z ** 2 / 2)
        dedans += list(z.abs() < 1)
    return float(np.mean(lv)), float(np.mean(dedans))


def test_passe(joues: pd.DataFrame, a_priori: pd.Series) -> pd.DataFrame:
    """Une ligne par joueur qui a joué une semaine t ≥ 2 : ses moyennes d'avant t, son a priori et ses points
    réels de t."""
    lignes = []
    for semaine in sorted(joues["semaine"].unique())[1:]:
        reels = joues[joues["semaine"] == semaine].set_index("nom")[["points", "position", "equipe_fantasy"]]
        lignes.append(moyennes_avant(joues, semaine, a_priori).join(reels, how="inner").assign(semaine=semaine))
    return pd.concat(lignes).reset_index()


def erreur(test: pd.DataFrame, poids: float, k: float = A_PRIORI_MATCHS) -> float:
    return float((test["points"] - projeter(test, poids, k)).abs().mean())


def comparer_sleeper(test: pd.DataFrame, hebdo: pd.DataFrame, saison: int) -> None:
    """Erreur de la projection maison et de la projection Sleeper sur les mêmes joueurs-semaines du test."""
    regles = bareme()
    ids = (hebdo.dropna(subset=["sleeper_id"]).drop_duplicates("nom").set_index("nom")["sleeper_id"]
           .astype("int64").astype(str))
    sleeper = pd.concat({t: points_projetes(saison, t, regles=regles) for t in sorted(test["semaine"].unique())})
    t = test.assign(maison=projeter(test), sleeper_id=test["nom"].map(ids))
    t["sleeper"] = [sleeper.get((s, pid), np.nan) for s, pid in zip(t["semaine"], t["sleeper_id"])]
    couverts = t.dropna(subset=["sleeper"])
    lignes = []
    for position, g in [*couverts.groupby("position")] + [("Toutes", couverts)]:
        ligne = {"position": position, "projections": len(g)}
        for source in ["maison", "sleeper"]:
            e = g["points"] - g[source]
            ligne |= {f"mae_{source}": e.abs().mean(), f"rmse_{source}": np.sqrt((e ** 2).mean()),
                      f"biais_{source}": e.mean()}
        lignes.append(ligne)
    print(f"\nProjection maison face à la projection Sleeper (Rotowire, barème de la ligue), mêmes joueurs-semaines "
          f"({len(couverts)} sur {len(t)} couverts par Sleeper) :")
    print(pd.DataFrame(lignes).set_index("position").reindex(POSITIONS + ["Toutes"]).round(2).to_string())
    debut = couverts["semaine"] <= 5
    print("Semaines 2 à 5 : " + " · ".join(f"{s} {(couverts.loc[debut, 'points'] - couverts.loc[debut, s]).abs().mean():.2f}"
                                          for s in ["maison", "sleeper"])
          + " ; mélange 75 % Sleeper, toutes semaines : "
          + f"{(couverts['points'] - 0.75 * couverts['sleeper'] - 0.25 * couverts['maison']).abs().mean():.2f}")


def projections_a_venir(hebdo: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """Projection de la semaine qui suit la dernière de war_hebdo, pour chaque joueur : maison, Sleeper (en direct)
    et retenue, avec son écart-type ; et l'écart-type de chaque position. Utilisée par main() et par
    donnees_saison.py (application, DEP-02)."""
    joues = hebdo[hebdo["statut"] == "joué"]
    rosters = joues[joues["equipe_fantasy"] != AGENTS_LIBRES]
    a_priori, precedente, _ = a_priori_saison_precedente(hebdo)
    a_venir = int(hebdo["semaine"].max()) + 1
    projections = moyennes_avant(joues, a_venir, a_priori)
    projections["projection_maison"] = projeter(projections)
    projections["ecart_type"], ecart_type_position = ecarts_types_avant(joues, rosters, a_venir)
    infos = (hebdo.sort_values("semaine").groupby("nom")
             [["sleeper_id", "position", "equipe_nfl", "equipe_fantasy", "statut"]].last())
    projections = projections.join(infos)
    ids = projections["sleeper_id"].dropna().astype("int64").astype(str)
    try:
        sleeper = points_projetes(precedente + 1, a_venir, rafraichir=True)
        projections["projection_sleeper"] = ids.map(sleeper).reindex(projections.index)
    except Exception as erreur_sleeper:  # API injoignable : la projection maison sert pour tous
        print(f"\n⚠ Projections Sleeper indisponibles ({erreur_sleeper}) : projection maison pour tous.")
        projections["projection_sleeper"] = np.nan
    projections["source"] = np.where(projections["projection_sleeper"].notna(), "sleeper", "maison")
    projections["projection"] = projections["projection_sleeper"].fillna(projections["projection_maison"])
    projections["absent_derniere_semaine"] = projections["statut"] == "absent"
    projections = (projections.reset_index()
                   .assign(semaine=a_venir, sleeper_id=lambda d: d["sleeper_id"].astype("Int64"))
                   .sort_values("projection", ascending=False)
                   [["semaine", "sleeper_id", "nom", "position", "equipe_nfl", "equipe_fantasy", "matchs",
                     "moy_saison", "moy_recente", "a_priori", "deuxieme_annee", "change_equipe", "projection_maison",
                     "projection_sleeper", "projection", "source", "ecart_type", "absent_derniere_semaine"]])
    return projections, ecart_type_position


def enregistrer(projections: pd.DataFrame, ecart_type_position: pd.Series) -> None:
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    projections.round(2).to_csv(SORTIE, index=False, encoding="utf-8")
    ecart_type_position.rename("ecart_type").round(2).to_csv(SORTIE_POSITIONS, index_label="position")


def main():
    hebdo = pd.read_csv(WAR_HEBDO)
    joues = hebdo[hebdo["statut"] == "joué"]
    derniere = int(hebdo["semaine"].max())

    a_priori, precedente, paires = a_priori_saison_precedente(hebdo)

    # 1. Test sur les semaines passées, joueurs des rosters.
    test = test_passe(joues, a_priori)
    test = test[test["equipe_fantasy"] != AGENTS_LIBRES]
    lignes = []
    for position, groupe in [*test.groupby("position")] + [("Toutes", test)]:
        methode, sans, naive = erreur(groupe, POIDS_RECENT), erreur(groupe, POIDS_RECENT, 0), erreur(groupe, 0.0, 0)
        lignes.append({"position": position, "projections": len(groupe), "erreur_methode": methode,
                       "sans_a_priori": sans, "erreur_naive": naive, "difference": methode - naive})
    bilan = pd.DataFrame(lignes).set_index("position").reindex(POSITIONS + ["Toutes"])
    print(f"Test sur les semaines 2 à {derniere} (chaque semaine projetée avec les semaines d'avant), joueurs des "
          f"rosters, matchs joués.\nErreur absolue moyenne en points, méthode ({POIDS_RECENT:.0%} forme récente, "
          f"a priori {precedente} pour {A_PRIORI_MATCHS} matchs), même méthode sans a priori, et base naïve "
          f"(moyenne saison seule) :\n")
    print(bilan.round(2).to_string())
    debut = test["semaine"] <= 5
    print(f"Semaines 2 à 5 : {erreur(test[debut], POIDS_RECENT):.2f} avec a priori, "
          f"{erreur(test[debut], POIDS_RECENT, 0):.2f} sans ; semaines 6 à {derniere} : "
          f"{erreur(test[~debut], POIDS_RECENT):.2f} avec, {erreur(test[~debut], POIDS_RECENT, 0):.2f} sans.")

    print(f"\nErreur selon le poids de l'a priori {precedente}, en matchs (toutes positions) :")
    print(pd.DataFrame({"a_priori_matchs": A_PRIORI_TESTES,
                        "erreur": [erreur(test, POIDS_RECENT, k) for k in A_PRIORI_TESTES]})
          .round(3).to_string(index=False))
    # Prime de 2e année et poids réduit après un changement d'équipe : d'abord mesurés sur l'historique, puis
    # vérifiés sur la saison en cours. L'erreur quadratique vise la moyenne (les points espérés que l'optimiseur
    # additionne) ; l'erreur absolue vise la médiane, que la prime dégrade forcément (quelques gros bonds).
    groupe_h = np.select([paires["deuxieme_annee"] & ~paires["change_equipe"], paires["change_equipe"]],
                         ["2e année", "changement d'équipe"], "autres")
    print(f"\nSaison suivante face à la précédente, {paires['saison'].min()} à {paires['saison_suivante'].max()} "
          f"(résidu = réel − prévision par position des « autres », en points par match) :")
    print(paires.groupby(groupe_h).agg(
        paires=("residu", "size"), residu_moyen=("residu", "mean"), residu_median=("residu", "median"),
        erreur_type=("residu", lambda r: r.std() / np.sqrt(len(r))),
        correlation=("points_par_match", lambda x: np.corrcoef(x, paires.loc[x.index, "points_par_match_suivante"])[0, 1]),
    ).round(2).to_string())
    prime = float(paires.loc[groupe_h == "2e année", "residu"].mean())
    simple = test.assign(a_priori=test["a_priori"] - prime * test["deuxieme_annee"].astype(bool), change_equipe=False)
    groupe_t = np.select([test["deuxieme_annee"].astype(bool), test["change_equipe"].astype(bool)],
                         ["2e année", "changement d'équipe"], "autres")
    lignes = []
    for nom, masque in [(g, groupe_t == g) for g in ["2e année", "changement d'équipe", "autres"]] + [("Toutes", None)]:
        t_aj, t_si = (test, simple) if masque is None else (test[masque], simple[masque])
        e_aj, e_si = t_aj["points"] - projeter(t_aj), t_si["points"] - projeter(t_si)
        lignes.append({"groupe": nom, "projections": len(t_aj), "biais_simple": e_si.mean(), "biais_ajuste": e_aj.mean(),
                       "rmse_simple": np.sqrt((e_si ** 2).mean()), "rmse_ajuste": np.sqrt((e_aj ** 2).mean()),
                       "mae_simple": e_si.abs().mean(), "mae_ajuste": e_aj.abs().mean()})
    print(f"\nSemaines 2 à {derniere} : a priori simple, puis ajusté (prime de 2e année {prime:+.2f} pt par match, "
          f"poids de l'a priori × {FACTEUR_CHANGEMENT:.2f} après un changement d'équipe). Biais = réel − projection :")
    print(pd.DataFrame(lignes).set_index("groupe").round(3).to_string())

    comparer_sleeper(test, hebdo, precedente + 1)

    print("\nErreur selon le poids de la moyenne des 3 derniers matchs (toutes positions, avec a priori) :")
    print(pd.DataFrame({"poids_recent": POIDS_TESTES,
                        "erreur": [erreur(test, p) for p in POIDS_TESTES]}).round(3).to_string(index=False))
    ecart = test[(test["moy_recente"] - test["moy_saison"]).abs() > 5]
    print(f"\nQuand la forme récente s'écarte de plus de 5 points de la moyenne saison ({len(ecart)} cas) : "
          f"erreur {erreur(ecart, 0.0, 0):.2f} avec la moyenne saison seule, {erreur(ecart, 1.0, 0):.2f} avec la "
          f"forme récente seule (sans a priori).")

    rosters = joues[joues["equipe_fantasy"] != AGENTS_LIBRES]
    print(f"\nÉcart-type hebdomadaire (OPT-06) : poids de la variance de position, en pseudo-matchs. Semaines 4 à "
          f"{derniere}, joueurs des rosters ; une part à moins d'un écart-type proche de 68 % = bien calibré :")
    print(pd.DataFrame([{"pseudo_matchs": k, **dict(zip(["log_vraisemblance", "part_a_1_sigma"],
                                                         vraisemblance(joues, rosters, k, a_priori)))}
                        for k in PSEUDO_TESTES]).round(3).to_string(index=False))

    # 2. Projection de la semaine à venir, avec toutes les semaines jouées.
    projections, ecart_type_position = projections_a_venir(hebdo)
    enregistrer(projections, ecart_type_position)
    a_venir = int(projections["semaine"].iloc[0])
    print(f"\nÉcart-type hebdomadaire par position (variance intra-joueur poolée) : "
          + ", ".join(f"{p} {v:.1f}" for p, v in ecart_type_position.items()) + f" → {SORTIE_POSITIONS}")

    moi = projections[projections["equipe_fantasy"].str.endswith(f"({MOI})")]
    print(f"\nProjections de la semaine {a_venir}, joueurs d'{MOI} :")
    print(moi.drop(columns=["semaine", "sleeper_id", "equipe_fantasy"]).round(1).to_string(index=False))
    print(f"Source de la projection retenue : {projections['source'].value_counts().to_dict()}")
    print(f"\n{len(projections)} joueurs projetés ({(projections['equipe_fantasy'] != AGENTS_LIBRES).sum()} dans "
          f"les rosters) → {SORTIE}")


if __name__ == "__main__":
    main()
