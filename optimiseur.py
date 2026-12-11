"""Optimiseur d'alignement d'izzi pour la semaine à venir (OPT-03, exclusions et secours OPT-04).

Utilisation :
    python optimiseur.py                # roster d'izzi en direct sur l'API Sleeper
    python optimiseur.py --hors-ligne   # roster de data/raw/roster_joueurs.csv (collecte.py)
    → data/processed/alignement_izzi.csv  (une ligne par joueur : case choisie ou raison d'être sur le banc)
    → affiche les joueurs exclus et leur raison, l'alignement optimal, un remplaçant de secours pour chaque
      titulaire Questionable ou Doubtful, le banc, et la comparaison avec l'alignement actuel dans Sleeper

Entrées :
- data/processed/projections_semaine.csv (OPT-01) : points projetés de chaque joueur pour la semaine à venir ;
- règles d'alignement de la ligue (OPT-02, regles_alignement.py) : 11 cases et positions admises ;
- roster d'izzi (Sleeper) : joueurs, IR (reserve), taxi, titulaires actuels ;
- base des joueurs Sleeper (data/players_nfl.json, equipe.py) : équipe NFL, positions et statut de blessure
  (injury_status). Le cache est retéléchargé s'il a plus de 24 h ; son âge est affiché ;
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
"""

import sys
import time
from datetime import datetime
from pathlib import Path

import nflreadpy as nfl
import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment

from equipe import CACHE_JOUEURS, charger_joueurs
from ligue import API, LEAGUE_ID, get_json
from rapport import MOI
from regles_alignement import ROSTER_JOUEURS, lire_regles, positions_joueur
from war_distributions import roster_id_moi

PROJECTIONS = Path("data/processed/projections_semaine.csv")
SORTIE = Path(f"data/processed/alignement_{MOI}.csv")
BLESSES = {"Out", "IR", "Sus", "PUP", "NA", "COV"}  # exclus d'office (suspendu, PUP, non disponible, Covid)
A_SURVEILLER = {"Questionable", "Doubtful"}  # alignables, avec avertissement et remplaçant de secours
EQUIPES_SLEEPER_NFLVERSE = {"LAR": "LA"}  # codes d'équipe qui diffèrent entre Sleeper et nflverse
INTERDIT = -1e9  # score d'un joueur dans une case qui ne l'admet pas
RESTER = 1e-4  # bonus d'un titulaire actuel dans sa case : départage les ex æquo sans changer le total


def roster_moi(hors_ligne: bool, cases: list[dict]) -> dict:
    """Joueurs, IR, taxi et titulaires actuels d'izzi : en direct (API Sleeper) ou depuis data/raw.
    alignement_actuel : sleeper_id du titulaire de chaque case, dans l'ordre des cases ("" si vide)."""
    rid = roster_id_moi()
    if not hors_ligne:
        roster = next(r for r in get_json(f"{API}/league/{LEAGUE_ID}/rosters") if r["roster_id"] == rid)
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
    """Une ligne par joueur du roster : positions admises, projection, blessure et raison d'être écarté (vide si
    alignable)."""
    lignes = []
    for pid in roster["joueurs"]:
        j = joueurs_sleeper.get(pid, {})
        equipe = j.get("team") or ""
        blessure = j.get("injury_status") or ""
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
        lignes.append({"sleeper_id": pid, "nom": j.get("full_name") or pid, "positions": positions_joueur(j),
                       "equipe_nfl": equipe, "blessure": blessure, "ecarte": ecarte,
                       "projection": projections.get(pid, np.nan), "titulaire_actuel": pid in roster["titulaires"]})
    d = pd.DataFrame(lignes)
    d["sans_projection"] = d["projection"].isna()
    d["projection"] = d["projection"].fillna(0.0)
    return d


def optimiser(cases: list[dict], d: pd.DataFrame) -> pd.Series:
    """Case attribuée à chaque joueur alignable (index de d → indice de case), par affectation exacte."""
    alignables = d[d["ecarte"] == ""]
    case_actuelle = alignables["case_actuelle"] if "case_actuelle" in alignables else pd.Series("", alignables.index)
    gains = np.array([[(j["projection"] + RESTER * (case_actuelle[i] == c["case"]))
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


def calculer(hors_ligne: bool = False) -> dict:
    """Tout le calcul de l'optimiseur, pour ce script et pour la page « Alignement optimal » d'app_war.py.

    Rend : semaine, cases, d (une ligne par joueur du roster, avec sa case recommandée), alignement_actuel
    (sleeper_id par case), bye, plans de secours des titulaires incertains (index de d → plan), et les heures de mise
    à jour (roster, base des joueurs Sleeper, projections).
    """
    projections_csv = pd.read_csv(PROJECTIONS, dtype={"sleeper_id": str})
    semaine = int(projections_csv["semaine"].iloc[0])
    projections = projections_csv.dropna(subset=["sleeper_id"]).set_index("sleeper_id")["projection"]
    cases = lire_regles()["cases"]
    roster = roster_moi(hors_ligne, cases)
    bye = equipes_en_bye(semaine)

    joueurs_sleeper = charger_joueurs()  # retéléchargé si le cache a plus de 24 h
    d = candidats(roster, joueurs_sleeper, projections, bye)
    case_de = {pid: cases[k]["case"] for k, pid in enumerate(roster["alignement_actuel"]) if pid}
    d["case_actuelle"] = d["sleeper_id"].map(case_de).fillna("")
    affectation = garder_places(optimiser(cases, d), cases, d, roster["alignement_actuel"])
    d["case"] = d.index.map(lambda i: cases[affectation[i]]["case"] if i in affectation.index else "")
    d["ordre"] = d.index.map(lambda i: affectation.get(i, len(cases)))
    douteux = d[(d["case"] != "") & d["blessure"].isin(A_SURVEILLER)]
    return {
        "semaine": semaine, "cases": cases, "d": d, "bye": bye, "source": roster["source"],
        "alignement_actuel": roster["alignement_actuel"],
        "plans": {i: secours(cases, d, i) for i in douteux.index},
        "maj_roster": datetime.now() if not hors_ligne else datetime.fromtimestamp(ROSTER_JOUEURS.stat().st_mtime),
        "maj_joueurs": datetime.fromtimestamp(CACHE_JOUEURS.stat().st_mtime),
        "maj_projections": datetime.fromtimestamp(PROJECTIONS.stat().st_mtime),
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

    print(f"Optimiseur d'{MOI}, semaine {semaine} · roster : {roster['source']} · statuts de blessure Sleeper "
          f"mis à jour il y a {age_cache:.0f} h · équipes en bye : {', '.join(sorted(bye)) or 'aucune'}\n")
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
