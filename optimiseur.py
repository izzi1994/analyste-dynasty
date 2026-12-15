"""Optimiseur d'alignement d'izzi pour la semaine à venir (OPT-03, exclusions et secours OPT-04, victoire max OPT-06,
projections Sleeper OPT-08).

Utilisation :
    python optimiseur.py                # roster d'izzi en direct sur l'API Sleeper
    python optimiseur.py --hors-ligne   # roster de data/raw/roster_joueurs.csv (collecte.py)
    → data/processed/alignement_izzi.csv  (une ligne par joueur : case choisie ou raison d'être sur le banc)
    → affiche les joueurs exclus et leur raison, l'alignement optimal, un remplaçant de secours pour chaque
      titulaire Questionable ou Doubtful, le banc, et la comparaison avec l'alignement actuel dans Sleeper

Entrées :
- projections de la semaine (OPT-08) : celles de Sleeper, relues en direct à chaque calcul (elles bougent jusqu'au
  coup d'envoi : blessures, inactifs) et recalculées au barème de la ligue (projections_sleeper.py). Un joueur
  absent des projections Sleeper, ou tous si Sleeper est injoignable, prend la projection maison de
  data/processed/projections_semaine.csv (OPT-01), qui donne aussi la semaine et les écarts-types (OPT-06) ;
- règles d'alignement de la ligue (OPT-02, regles_alignement.py) : 11 cases et positions admises ;
- roster d'izzi (Sleeper) : joueurs, IR (reserve), taxi, titulaires actuels ;
- statut de blessure (injury_status) : celui des projections Sleeper, relues à chaque calcul (DEP-04) ; pour un
  joueur absent des projections, ou si Sleeper est injoignable, celui de la base des joueurs ;
- base des joueurs Sleeper (data/players_nfl.json, equipe.py) : équipe NFL, positions et statut de blessure de
  secours. Le cache est retéléchargé s'il a plus de 24 h (Sleeper demande de ne pas la lire plus d'une fois par
  jour) ;
- calendrier nflverse : équipes en bye la semaine projetée.

À total égal, un titulaire actuel garde sa case (bonus RESTER, bien plus petit que le centième de point des
projections) : sans ce départage, les joueurs admis dans plusieurs cases (WR en WR ou en FLEX…) étaient répartis au
hasard, et l'optimiseur proposait des changements de case inutiles.

Méthode : maximiser la somme des points projetés des 11 titulaires, chaque case recevant un joueur admis
(positions_joueur) et chaque joueur au plus une case. C'est un problème d'affectation : il est résolu exactement par
scipy.optimize.linear_sum_assignment (algorithme hongrois), pas par un remplissage glouton case par case. Le glouton
peut se tromper avec les FLEX : placer d'abord le meilleur RB en SUPER_FLEX peut priver une case RB, alors que
le QB 2 y aurait rapporté plus.

Joueurs exclus avant l'optimisation (liste affichée, avec la raison) :
- en bye : leur équipe NFL n'a pas de match la semaine projetée (calendrier nflverse) ;
- blessés : injury_status Sleeper Out, IR, Sus (suspendu), PUP (physiquement inapte), NA (non disponible) ou
  COV (protocole Covid) ;
- en IR ou dans le taxi squad du roster : Sleeper ne permet pas de les aligner.
Les autres statuts restent alignables avec leur projection entière. Questionable et Doubtful sont signalés par un
avertissement, et chaque titulaire ainsi signalé reçoit un plan de secours : on relance l'optimisation sans lui.
Le secours est le joueur du banc qui entre alors ; si aucun joueur du banc n'est admis dans sa case, un autre
titulaire change de case pour lui faire place (ex. un WR passe de WRRB_FLEX en WR et un RB du banc entre en
WRRB_FLEX), et ce déplacement est affiché. Chaque plan suppose un seul forfait ; un même joueur peut servir de
secours à plusieurs titulaires.
Un joueur sans projection (aucun match joué cette saison) vaut 0 point. S'il manque de joueurs disponibles pour
une case, elle reste vide.

Mode « victoire max » (OPT-06) : maximiser la probabilité de battre l'adversaire de la semaine plutôt que les points.
- Adversaire : l'équipe qui a le même matchup_id qu'izzi cette semaine (API Sleeper, /matchups/<semaine>). On
  suppose qu'il aligne son meilleur alignement par points projetés, avec les mêmes exclusions (bye, blessés, IR,
  taxi) : μ_adv = somme de ses projections, σ²_adv = somme des variances de ses titulaires.
- Écart-type de chaque joueur : colonne ecart_type de projections_semaine.csv (projections.py, rétréci vers la
  position) ; un joueur sans match prend l'écart-type de sa position (ecarts_types_positions.csv).
- Les 20 meilleurs alignements d'izzi par points projetés (N_ALIGNEMENTS), distincts par l'ensemble des titulaires :
  deux alignements qui ne font que permuter les mêmes joueurs entre cases ont le même total et la même variance.
  Ils sont énumérés exactement par la méthode de Lawler : le meilleur alignement {t1…t11} sépare les autres en
  11 sous-problèmes disjoints (« sans t1 », « avec t1 mais sans t2 », …), chacun résolu par la même affectation
  avec des joueurs exclus ou forcés ; on prend à chaque fois le meilleur sous-problème restant.
- Pour chacun : P(victoire) = Φ((μ_izzi − μ_adv) / √(σ²_izzi + σ²_adv)), les scores des joueurs étant supposés
  indépendants (σ²_izzi = somme des variances des titulaires). On garde le plus probable ; à égalité, le plus de
  points.
Quand les deux modes diffèrent, c'est que la variance compte : favori, on préfère un alignement moins dispersé (il
protège l'avance) ; outsider, un alignement plus dispersé (il donne plus de chances d'un gros score). Le gain est en
général de quelques dixièmes de point de probabilité : les écarts-types des joueurs d'une même position sont
proches. Hors ligne, le mode victoire n'est pas calculé (adversaire de la semaine inconnu).
"""

import sys
import time
from datetime import datetime
from pathlib import Path

import nflreadpy as nfl
import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment
from scipy.stats import norm

from equipe import CACHE_JOUEURS, charger_joueurs
from contexte import Chemin, courant, league_id
from ligue import API, get_json
from projections import SORTIE_POSITIONS as ECARTS_TYPES_POSITIONS
from projections_sleeper import points_projetes, statuts_blessure
from rapport import MOI
from regles_alignement import ROSTER_JOUEURS, lire_regles, positions_joueur
from war_distributions import roster_id_moi

PROJECTIONS = Chemin("processed/projections_semaine.csv")
SORTIE = Chemin(f"processed/alignement_{MOI}.csv")
BLESSES = {"Out", "IR", "Sus", "PUP", "NA", "COV"}  # exclus d'office (suspendu, PUP, non disponible, Covid)
A_SURVEILLER = {"Questionable", "Doubtful"}  # alignables, avec avertissement et remplaçant de secours
EQUIPES_SLEEPER_NFLVERSE = {"LAR": "LA"}  # codes d'équipe qui diffèrent entre Sleeper et nflverse
INTERDIT = -1e9  # score d'un joueur dans une case qui ne l'admet pas
RESTER = 1e-4  # bonus d'un titulaire actuel dans sa case : départage les ex æquo sans changer le total
FORCER = 1e4  # bonus d'un joueur forcé titulaire (méthode de Lawler) : plus que tout écart de projection
N_ALIGNEMENTS = 20  # alignements candidats du mode victoire max


def roster_moi(hors_ligne: bool, cases: list[dict], rid: int | None = None) -> dict:
    """Joueurs, IR, taxi et titulaires actuels d'izzi (ou de l'équipe rid) : en direct (API Sleeper) ou depuis
    data/raw. alignement_actuel : sleeper_id du titulaire de chaque case, dans l'ordre des cases ("" si vide)."""
    rid = roster_id_moi() if rid is None else rid
    if not hors_ligne:
        roster = next(r for r in get_json(f"{API}/league/{league_id()}/rosters") if r["roster_id"] == rid)
        starters = list(roster.get("starters") or [])
        actuel = [("" if p == "0" else p) for p in (starters + [""] * len(cases))[:len(cases)]]
        return {"source": "API Sleeper (en direct)", "joueurs": roster.get("players") or [],
                "ir": set(roster.get("reserve") or []), "taxi": set(roster.get("taxi") or []),
                "titulaires": [p for p in actuel if p], "alignement_actuel": actuel}
    r = pd.read_csv(ROSTER_JOUEURS, dtype={"player_id": str})
    r = r[r["roster_id"] == rid]
    par_case = {c: list(g["player_id"]) for c, g in r[r["statut"] == "titulaire"].groupby("poste_alignement")}
    actuel = [par_case.get(c["case"], []).pop(0) if par_case.get(c["case"]) else "" for c in cases]
    return {"source": f"{ROSTER_JOUEURS} (hors ligne)", "joueurs": r["player_id"].tolist(),
            "ir": set(r.loc[r["statut"] == "ir", "player_id"]), "taxi": set(r.loc[r["statut"] == "taxi", "player_id"]),
            "titulaires": [p for p in actuel if p], "alignement_actuel": actuel}


def equipes_en_bye(semaine: int) -> set[str]:
    calendrier = nfl.load_schedules([nfl.get_current_season()]).to_pandas()
    calendrier = calendrier[calendrier["game_type"] == "REG"]
    toutes = set(calendrier["home_team"]) | set(calendrier["away_team"])
    du_jour = calendrier[calendrier["week"] == semaine]
    return toutes - set(du_jour["home_team"]) - set(du_jour["away_team"])


def candidats(roster: dict, joueurs_sleeper: dict, projections: pd.DataFrame, bye: set[str]) -> pd.DataFrame:
    """Une ligne par joueur du roster : positions admises, projection et son écart-type, blessure et raison d'être
    écarté (vide si alignable). projections : sleeper_id → colonnes projection et ecart_type."""
    lignes = []
    for pid in roster["joueurs"]:
        j = joueurs_sleeper.get(pid, {})
        equipe = j.get("team") or ""
        # Statut des projections Sleeper (plus frais), sinon celui de la base des joueurs.
        frais = projections["blessure"].get(pid) if "blessure" in projections else None
        blessure = frais if isinstance(frais, str) else (j.get("injury_status") or "")
        if EQUIPES_SLEEPER_NFLVERSE.get(equipe, equipe) in bye:
            ecarte = f"bye ({equipe})"
        elif blessure in BLESSES:
            ecarte = f"blessé ({blessure})"
        elif pid in roster["ir"]:
            ecarte = "case IR du roster"
        elif pid in roster["taxi"]:
            ecarte = "taxi squad"
        elif not equipe:
            ecarte = "sans équipe NFL"
        else:
            ecarte = ""
        lignes.append({"sleeper_id": pid, "nom": j.get("full_name") or " ".join(filter(None, [j.get("first_name"), j.get("last_name")])) or pid, "positions": positions_joueur(j),
                       "equipe_nfl": equipe, "blessure": blessure, "ecarte": ecarte,
                       "projection": projections["projection"].get(pid, np.nan),
                       "source": projections["source"].get(pid, "") if "source" in projections else "",
                       "ecart_type": projections["ecart_type"].get(pid, np.nan),
                       "position": j.get("position") or "", "titulaire_actuel": pid in roster["titulaires"]})
    d = pd.DataFrame(lignes)
    d["sans_projection"] = d["projection"].isna()
    d["projection"] = d["projection"].fillna(0.0)
    sigma_position = pd.read_csv(ECARTS_TYPES_POSITIONS).set_index("position")["ecart_type"]
    premiere = d["positions"].map(lambda p: p[0] if p else "")
    d["ecart_type"] = (d["ecart_type"].fillna(d["position"].map(sigma_position))
                       .fillna(premiere.map(sigma_position)).fillna(sigma_position.mean()))
    return d


def optimiser(cases: list[dict], d: pd.DataFrame, forces: frozenset = frozenset()) -> pd.Series:
    """Case attribuée à chaque joueur alignable (index de d → indice de case), par affectation exacte. forces :
    index de joueurs à faire jouer (bonus FORCER) ; à l'appelant de vérifier qu'ils ont bien une case."""
    alignables = d[d["ecarte"] == ""]
    case_actuelle = alignables["case_actuelle"] if "case_actuelle" in alignables else pd.Series("", alignables.index)
    gains = np.array([[(j["projection"] + RESTER * (case_actuelle[i] == c["case"]) + FORCER * (i in forces))
                       if set(j["positions"]) & set(c["positions"]) else INTERDIT
                       for i, j in alignables.iterrows()] for c in cases]).reshape(len(cases), len(alignables))
    lignes, colonnes = linear_sum_assignment(gains, maximize=True)
    gardes = gains[lignes, colonnes] > INTERDIT / 2  # une case sans joueur admis disponible reste vide
    return pd.Series(lignes[gardes], index=alignables.index[colonnes[gardes]])


def garder_places(affectation: pd.Series, cases: list[dict], d: pd.DataFrame, actuel: list[str]) -> pd.Series:
    """Entre cases de même type (les 3 WRRB_FLEX…), redonne à chaque titulaire actuel sa place exacte : même
    alignement, mais la comparaison case par case avec Sleeper reste lisible."""
    place = {pid: k for k, pid in enumerate(actuel) if pid}
    nouvelle = affectation.copy()
    for code in {c["case"] for c in cases}:
        indices = [k for k, c in enumerate(cases) if c["case"] == code]
        joueurs = [i for i, k in affectation.items() if k in indices]
        gardes = {i: place[d.loc[i, "sleeper_id"]] for i in joueurs if place.get(d.loc[i, "sleeper_id"]) in indices}
        libres = iter(k for k in indices if k not in gardes.values())
        for i in joueurs:
            nouvelle[i] = gardes[i] if i in gardes else next(libres)
    return nouvelle


def meilleurs_alignements(cases: list[dict], d: pd.DataFrame, n: int = N_ALIGNEMENTS) -> list[pd.Series]:
    """Les n meilleurs alignements par points projetés, distincts par l'ensemble des titulaires (méthode de Lawler).
    Chacun est une affectation comme celle d'optimiser (index de d → indice de case), du meilleur au moins bon."""
    def resoudre(forces: frozenset, exclus: frozenset):
        dd = d.copy()
        dd.loc[list(exclus), "ecarte"] = "exclu (énumération)"
        affectation = optimiser(cases, dd, forces)
        if not forces <= set(affectation.index):
            return None  # impossible de faire jouer tous les joueurs forcés
        return dd.loc[affectation.index, "projection"].sum(), affectation

    trouves, file, compteur = [], [], 0
    premier = resoudre(frozenset(), frozenset())
    if premier is None:
        return []
    file.append((-premier[0], compteur, frozenset(), frozenset(), premier[1]))
    while file and len(trouves) < n:
        file.sort(key=lambda x: (x[0], x[1]))
        _, _, forces, exclus, affectation = file.pop(0)
        trouves.append(affectation)
        titulaires = [i for i in affectation.sort_values().index if i not in forces]
        for k, joueur in enumerate(titulaires):
            sous = resoudre(forces | frozenset(titulaires[:k]), exclus | {joueur})
            if sous is not None:
                compteur += 1
                file.append((-sous[0], compteur, forces | frozenset(titulaires[:k]), exclus | {joueur}, sous[1]))
    return trouves


def nom_equipe(rid: int) -> str:
    """« Nom d'équipe (pseudo) » d'un roster, comme dans war_hebdo.csv."""
    rosters = pd.read_csv(Chemin("raw/rosters.csv"), dtype={"owner_id": str})
    gerants = pd.read_csv(Chemin("raw/gerants.csv"), dtype={"user_id": str})
    owner = rosters.loc[rosters["roster_id"] == rid, "owner_id"].iloc[0]
    g = gerants[gerants["user_id"] == owner].iloc[0]
    return (g["team_name"] if isinstance(g.get("team_name"), str) else g["display_name"]) + f" ({g['display_name']})"


def adversaire(semaine: int, joueurs_sleeper: dict, projections: pd.DataFrame, bye: set[str],
               cases: list[dict], rid: int | None = None) -> dict | None:
    """Adversaire de l'équipe rid (izzi par défaut) la semaine donnée (même matchup_id, API Sleeper) et son meilleur
    alignement par points projetés : nom, titulaires, μ et σ² de son score. None si l'équipe n'a pas de match cette
    semaine (éliminée des séries, par exemple)."""
    rid = roster_id_moi() if rid is None else rid
    matchups = get_json(f"{API}/league/{league_id()}/matchups/{semaine}")
    match = next((m.get("matchup_id") for m in matchups if m["roster_id"] == rid), None)
    rid_adv = next((m["roster_id"] for m in matchups
                    if match is not None and m.get("matchup_id") == match and m["roster_id"] != rid), None)
    if rid_adv is None:
        return None
    d = candidats(roster_moi(False, cases, rid_adv), joueurs_sleeper, projections, bye)
    titulaires = d.loc[optimiser(cases, d).index]
    return {"roster_id": rid_adv, "nom": nom_equipe(rid_adv), "titulaires": titulaires,
            "mu": titulaires["projection"].sum(), "variance": (titulaires["ecart_type"] ** 2).sum()}


def p_victoire(mu: float, variance: float, adv: dict) -> float:
    return float(norm.cdf((mu - adv["mu"]) / np.sqrt(variance + adv["variance"])))


def mode_victoire(cases: list[dict], d: pd.DataFrame, adv: dict, actuel: list[str]) -> dict:
    """Les N_ALIGNEMENTS meilleurs alignements par points, la probabilité de victoire de chacun, et celui qui la
    maximise (case_victoire, ordre_victoire ajoutés à d)."""
    candidats_ = meilleurs_alignements(cases, d)
    lignes = []
    for rang, affectation in enumerate(candidats_, start=1):
        t = d.loc[affectation.index]
        mu, variance = t["projection"].sum(), (t["ecart_type"] ** 2).sum()
        lignes.append({"rang": rang, "points": mu, "ecart_type": np.sqrt(variance),
                       "p_victoire": p_victoire(mu, variance, adv), "titulaires": frozenset(affectation.index)})
    tableau = pd.DataFrame(lignes)
    choix = int(tableau.sort_values(["p_victoire", "points"], ascending=False, kind="stable").index[0])
    affectation = garder_places(candidats_[choix], cases, d, actuel)
    return {"tableau": tableau, "choix": choix,
            "case": d.index.map(lambda i: cases[affectation[i]]["case"] if i in affectation.index else ""),
            "ordre": d.index.map(lambda i: affectation.get(i, len(cases)))}


def explication_victoire(r: dict) -> str:
    """Pourquoi « victoire max » diffère (ou non) de « points max », en une ou deux phrases chiffrées."""
    v, adv, d = r["victoire"], r["adversaire"], r["d"]
    t = v["tableau"]
    pts, vic = t.iloc[0], t.iloc[v["choix"]]
    ecart = pts["points"] - adv["mu"]
    qui = r.get("pseudo") or courant().pseudo
    statut = (f"{qui} est favori de {ecart:.1f} pts" if ecart > 0 else f"{qui} est outsider de {-ecart:.1f} pts")
    if v["choix"] == 0:
        return (f"Les deux modes choisissent le même alignement : {statut}, et aucun des {len(t) - 1} alignements "
                f"suivants par points ne compense ses points perdus par un écart-type plus favorable.")
    entrent = d.loc[list(vic["titulaires"] - pts["titulaires"])]
    sortent = d.loc[list(pts["titulaires"] - vic["titulaires"])]
    detail = " ; ".join(f"{e['nom']} ({e['projection']:.1f} pts, σ {e['ecart_type']:.1f})" for _, e in entrent.iterrows())
    contre = " ; ".join(f"{s['nom']} ({s['projection']:.1f} pts, σ {s['ecart_type']:.1f})" for _, s in sortent.iterrows())
    sens = ("moins dispersé : favori, il vaut mieux réduire l'incertitude pour protéger l'avance"
            if vic["ecart_type"] < pts["ecart_type"] else
            "plus dispersé : outsider, il faut de la variance pour espérer un gros score")
    return (f"{statut}. « Victoire max » (alignement n° {int(vic['rang'])} par points) fait jouer {detail} à la place "
            f"de {contre} : {vic['points'] - pts['points']:+.1f} pt projeté, mais un score {sens} (écart-type "
            f"d'équipe {pts['ecart_type']:.1f} → {vic['ecart_type']:.1f}). Probabilité de victoire "
            f"{pts['p_victoire']:.1%} → {vic['p_victoire']:.1%}.")


def secours(cases: list[dict], d: pd.DataFrame, titulaire_index) -> dict:
    """Plan de secours si un titulaire ne joue pas : nouvel alignement optimal sans lui. Rend les entrants (joueurs
    du banc), les déplacements de case des autres titulaires et la perte de points."""
    sans_lui = d.copy()
    sans_lui.loc[titulaire_index, "ecarte"] = "forfait supposé"
    nouvelle = optimiser(cases, sans_lui)
    avant = d.loc[d["case"] != "", "case"]
    apres = pd.Series([cases[i]["case"] for i in nouvelle.values], index=nouvelle.index)
    entrants = d.loc[apres.index.difference(avant.index)]
    deplaces = [(d.loc[i, "nom"], avant[i], apres[i]) for i in apres.index.intersection(avant.index)
                if avant[i] != apres[i]]
    return {"entrants": entrants, "deplaces": deplaces,
            "perte": d.loc[apres.index, "projection"].sum() - d.loc[avant.index, "projection"].sum()}


def projections_semaine(projections_csv: pd.DataFrame, semaine: int) -> tuple[pd.DataFrame, dict]:
    """sleeper_id → projection (Sleeper en direct, sinon maison), écart-type (maison) et statut de blessure (Sleeper,
    vide si Sleeper ne liste pas le joueur), et un résumé de la source : sleeper (lu ou non), erreur éventuelle."""
    csv = projections_csv.dropna(subset=["sleeper_id"]).set_index("sleeper_id")
    maison = csv["projection_maison"] if "projection_maison" in csv else csv["projection"]
    try:
        sleeper = points_projetes(nfl.get_current_season(), semaine, rafraichir=True)
        statuts = statuts_blessure(nfl.get_current_season(), semaine)  # même téléchargement, relu du cache
        erreur = ""
    except Exception as e:  # API injoignable : projection maison et statuts de la base des joueurs pour tous
        sleeper, statuts, erreur = pd.Series(dtype=float), pd.Series(dtype=object), str(e)
    index = maison.index.union(sleeper.index)
    projections = pd.DataFrame({"projection": sleeper.reindex(index).fillna(maison.reindex(index)),
                                "ecart_type": csv["ecart_type"].reindex(index),
                                "source": np.where(sleeper.reindex(index).notna(), "sleeper", "maison"),
                                "blessure": statuts.reindex(index)}, index=index)
    return projections, {"sleeper": not erreur, "erreur": erreur}


def calculer(hors_ligne: bool = False, pseudo: str | None = None) -> dict:
    """Tout le calcul de l'optimiseur, pour ce script et pour la page « Alignement optimal » d'app_war.py.

    Rend : semaine, cases, d (une ligne par joueur du roster, avec sa case recommandée), alignement_actuel
    (sleeper_id par case), bye, adversaire et victoire (mode victoire max, None hors ligne), plans de secours des titulaires incertains (index de d → plan), et les heures de mise
    à jour (roster, base des joueurs Sleeper, projections).
    pseudo : le gérant dont on optimise l'équipe ; par défaut l'utilisateur courant (contexte.py : izzi pour le script,
    l'utilisateur connecté dans app_war.py).
    """
    rid = roster_id_moi(pseudo)
    pseudo = pseudo or courant().pseudo
    projections_csv = pd.read_csv(PROJECTIONS, dtype={"sleeper_id": str})
    semaine = int(projections_csv["semaine"].iloc[0])
    if "ecart_type" not in projections_csv:
        raise RuntimeError(f"{PROJECTIONS} n'a pas de colonne ecart_type : relance python projections.py (OPT-06)")
    projections, source_projections = projections_semaine(projections_csv, semaine)
    cases = lire_regles()["cases"]
    roster = roster_moi(hors_ligne, cases, rid)
    bye = equipes_en_bye(semaine)

    joueurs_sleeper = charger_joueurs()  # retéléchargé si le cache a plus de 24 h
    d = candidats(roster, joueurs_sleeper, projections, bye)
    case_de = {pid: cases[k]["case"] for k, pid in enumerate(roster["alignement_actuel"]) if pid}
    d["case_actuelle"] = d["sleeper_id"].map(case_de).fillna("")
    affectation = garder_places(optimiser(cases, d), cases, d, roster["alignement_actuel"])
    d["case"] = d.index.map(lambda i: cases[affectation[i]]["case"] if i in affectation.index else "")
    d["ordre"] = d.index.map(lambda i: affectation.get(i, len(cases)))
    adv = victoire = None
    if not hors_ligne:  # l'adversaire de la semaine ne se lit qu'en direct
        adv = adversaire(semaine, joueurs_sleeper, projections, bye, cases, rid)
    if adv is not None:
        victoire = mode_victoire(cases, d, adv, roster["alignement_actuel"])
        d["case_victoire"], d["ordre_victoire"] = victoire.pop("case"), victoire.pop("ordre")
    douteux = d[(d["case"] != "") & d["blessure"].isin(A_SURVEILLER)]
    return {
        "pseudo": pseudo, "equipe": nom_equipe(rid),
        "adversaire": adv, "victoire": victoire,
        "semaine": semaine, "cases": cases, "d": d, "bye": bye, "source": roster["source"],
        "alignement_actuel": roster["alignement_actuel"],
        "plans": {i: secours(cases, d, i) for i in douteux.index},
        "maj_roster": datetime.now() if not hors_ligne else datetime.fromtimestamp(ROSTER_JOUEURS.stat().st_mtime),
        # Statuts de blessure : lus avec les projections Sleeper, sinon ceux de la base des joueurs (DEP-04).
        "maj_joueurs": (datetime.now() if source_projections["sleeper"]
                        else datetime.fromtimestamp(CACHE_JOUEURS.stat().st_mtime)),
        "maj_projections": (datetime.now() if source_projections["sleeper"]
                            else datetime.fromtimestamp(PROJECTIONS.stat().st_mtime)),
        "source_projections": source_projections,
    }


def texte_plan(plan: dict) -> str:
    """Plan de secours en une phrase : qui entre du banc, qui change de case."""
    if plan["entrants"].empty:
        relais = "aucun joueur du banc ne peut le remplacer"
    else:
        relais = "secours " + ", ".join(
            f"{e['nom']} ({e['equipe_nfl']}, {e['projection']:.1f}"
            + (f", lui aussi {e['blessure']}" if e["blessure"] in A_SURVEILLER else "") + ")"
            for _, e in plan["entrants"].iterrows())
    return relais + "".join(f" ; {n} passe de {a} à {b}" for n, a, b in plan["deplaces"])


def main():
    r = calculer(hors_ligne="--hors-ligne" in sys.argv)
    semaine, cases, d, bye = r["semaine"], r["cases"], r["d"], r["bye"]
    roster = {"source": r["source"]}
    age_cache = (time.time() - CACHE_JOUEURS.stat().st_mtime) / 3600

    sp = r["source_projections"]
    print("Projections : " + ("Sleeper en direct, barème de la ligue" if sp["sleeper"]
                              else f"maison (Sleeper injoignable : {sp['erreur']})"))
    statuts = ("lus avec les projections" if sp["sleeper"]
               else f"de la base des joueurs, mise à jour il y a {age_cache:.0f} h")
    print(f"Optimiseur d'{MOI}, semaine {semaine} · roster : {roster['source']} · statuts de blessure Sleeper "
          f"{statuts} · équipes en bye : {', '.join(sorted(bye)) or 'aucune'}\n")
    exclus = d[d["ecarte"] != ""].sort_values(["ecarte", "projection"], ascending=[True, False])
    print(f"Joueurs exclus ({len(exclus)}) :")
    print(exclus[["nom", "equipe_nfl", "projection", "ecarte"]].rename(columns={"ecarte": "raison"})
          .round(1).to_string(index=False))
    print(f"\nAlignement optimal :")
    titulaires = d[d["case"] != ""].sort_values("ordre")
    vue = titulaires[["case", "nom", "equipe_nfl", "projection", "blessure"]].copy()
    vue["blessure"] = vue["blessure"].where(vue["blessure"].isin(A_SURVEILLER), "")
    print(vue.round(1).to_string(index=False))
    vides = len(cases) - len(titulaires)
    print(f"\nTotal projeté : {titulaires['projection'].sum():.1f} points"
          + (f" ({vides} case(s) vide(s) faute de joueur disponible)" if vides else ""))
    douteux = titulaires[titulaires["blessure"].isin(A_SURVEILLER)]
    if len(douteux):
        print(f"\n⚠ {len(douteux)} titulaire(s) Questionable ou Doubtful : à vérifier avant leur match, avec un "
              "remplaçant de secours :")
        for i, t in douteux.iterrows():
            plan = r["plans"][i]
            print(f"  {t['case']:<10} {t['nom']} ({t['blessure']}, {t['projection']:.1f}) → {texte_plan(plan)} "
                  f"[{plan['perte']:+.1f} pt]")

    if r["victoire"] is not None:
        adv, v = r["adversaire"], r["victoire"]
        print(f"\nMode victoire max — adversaire : {adv['nom']}, {adv['mu']:.1f} pts projetés "
              f"(σ {np.sqrt(adv['variance']):.1f}, son meilleur alignement)")
        print(f"{N_ALIGNEMENTS} meilleurs alignements par points :")
        print(v["tableau"].drop(columns="titulaires").assign(p_victoire=lambda t: (100 * t["p_victoire"]).round(1))
              .round(1).to_string(index=False))
        print(explication_victoire(r))
        if v["choix"] != 0:
            vue = d[d["case_victoire"] != ""].sort_values("ordre_victoire")
            print("Alignement victoire max :")
            print(vue[["case_victoire", "nom", "equipe_nfl", "projection", "ecart_type"]].round(1)
                  .to_string(index=False))

    banc = d[(d["case"] == "") & (d["ecarte"] == "")].sort_values("projection", ascending=False)
    print("\nBanc disponible (moins bons projetés) :")
    print(banc[["nom", "positions", "equipe_nfl", "projection", "blessure"]]
          .assign(positions=lambda b: b["positions"].map("/".join)).round(1).to_string(index=False))

    actuels = d[d["titulaire_actuel"]]
    total_actuel = actuels.loc[actuels["ecarte"] == "", "projection"].sum()
    print(f"\nAlignement actuel dans Sleeper : {total_actuel:.1f} points projetés (joueurs écartés comptés 0), "
          f"soit {titulaires['projection'].sum() - total_actuel:+.1f} pour l'alignement optimal.")
    entrent = titulaires[~titulaires["titulaire_actuel"]]
    sortent = actuels[actuels["case"] == ""]
    if len(entrent) or len(sortent):
        print(f"Faire entrer : {', '.join(f'{n} ({p:.1f})' for n, p in zip(entrent['nom'], entrent['projection']))}")
        print(f"Faire sortir : {', '.join(f'{n} ({p:.1f}' + (f', {e}' if e else '') + ')' for n, p, e in zip(sortent['nom'], sortent['projection'], sortent['ecarte']))}")
    if d["sans_projection"].any():
        print(f"Sans projection (aucun match joué), comptés 0 : {', '.join(d.loc[d['sans_projection'], 'nom'])}")

    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    sortie = d.sort_values(["ordre", "projection"], ascending=[True, False]).assign(
        semaine=semaine, positions=lambda x: x["positions"].map("/".join),
        raison_banc=lambda x: np.where(x["case"] == "", x["ecarte"].replace("", "moins bon projeté"), ""))
    sortie[["semaine", "case", "sleeper_id", "nom", "positions", "equipe_nfl", "projection", "blessure",
            "raison_banc", "titulaire_actuel"]].round(2).to_csv(SORTIE, index=False, encoding="utf-8")
    print(f"\n→ {SORTIE}")


if __name__ == "__main__":
    main()
