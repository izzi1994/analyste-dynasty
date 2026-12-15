"""Règles d'alignement de la ligue : cases de départ, FLEX, SUPER_FLEX, banc, IR et taxi (OPT-02).

Utilisation :
    python regles_alignement.py          # lit data/raw/ligue.csv (collecte.py)
    python regles_alignement.py --api    # relit les règles en direct sur l'API Sleeper
    → data/processed/regles_alignement.json  (cases titulaires et positions admises, pour l'optimiseur)
    → affiche les cases, le nombre minimum et maximum de titulaires par position, et vérifie que les
      titulaires actuels des 12 équipes respectent ces règles

Pour l'optimiseur : `from regles_alignement import lire_regles, positions_joueur`.
- lire_regles() → {"cases": [{"case": "QB", "positions": ["QB"]}, …], "banc": 14, "ir": 3, "taxi": 3, …}
  dans l'ordre de Sleeper (QB, RB, RB, WR, WR, TE, FLEX…), sans le banc (BN).
- positions_joueur(joueur_sleeper) → positions offensives où le joueur peut être aligné.

Choix :
- Source : roster_positions de la ligue Sleeper, déjà collecté par collecte.py dans data/raw/ligue.csv (pas
  d'appel réseau, même données que les autres scripts) ; --api pour relire en direct si le commissaire change le
  format. Le banc compte les cases BN ; IR et taxi viennent de settings.reserve_slots et settings.taxi_slots.
- Positions admises par case : table ADMISES, codes Sleeper. Un code inconnu arrête le script (ValueError) plutôt
  que d'être ignoré : un optimiseur qui oublierait une case alignerait un titulaire de moins.
- Positions d'un joueur : ses fantasy_positions Sleeper offensives (QB, RB, WR, TE), pas seulement sa position :
  Travis Hunter est « DB » mais admis en WR, donc en FLEX. La ligue n'a ni K ni DEF.
- Nombre minimum et maximum de titulaires par position, déduits des cases : min = cases réservées à cette position,
  max = cases qui l'admettent.
"""

import json
import sys
from pathlib import Path

import pandas as pd

from equipe import charger_joueurs
from contexte import Chemin, league_id
from ligue import API, get_json

LIGUE = Chemin("raw/ligue.csv")
ROSTER_JOUEURS = Chemin("raw/roster_joueurs.csv")
SORTIE = Chemin("processed/regles_alignement.json")
POSITIONS = ["QB", "RB", "WR", "TE"]
POSITIONS_SPECIALES = ["K", "DEF"]  # alignées et projetées (Sleeper), mais sans WAR
CASES_IDP = {"DL", "LB", "DB", "IDP_FLEX"}  # ligues non supportées par l'application

# Codes de case Sleeper → positions admises (offensives et K/DEF/IDP, pour qu'un autre format soit lu sans erreur).
ADMISES = {
    "QB": ["QB"], "RB": ["RB"], "WR": ["WR"], "TE": ["TE"], "K": ["K"], "DEF": ["DEF"],
    "FLEX": ["RB", "WR", "TE"],
    "WRRB_FLEX": ["RB", "WR"],
    "REC_FLEX": ["WR", "TE"],
    "WRTE_FLEX": ["WR", "TE"],
    "SUPER_FLEX": ["QB", "RB", "WR", "TE"],
    "DL": ["DL"], "LB": ["LB"], "DB": ["DB"], "IDP_FLEX": ["DL", "LB", "DB"],
}
LIBELLES = {"FLEX": "FLEX (RB/WR/TE)", "WRRB_FLEX": "FLEX RB/WR", "REC_FLEX": "FLEX WR/TE",
            "WRTE_FLEX": "FLEX WR/TE", "SUPER_FLEX": "SUPER FLEX (QB/RB/WR/TE)"}
BANC = "BN"


def lire_regles(api: bool = False) -> dict:
    """Cases titulaires (ordre Sleeper) avec leurs positions admises, et tailles du banc, de l'IR et du taxi."""
    if api:
        ligue = get_json(f"{API}/league/{league_id()}")
        codes, reglages = ligue["roster_positions"], ligue["settings"]
        ir, taxi, source = reglages.get("reserve_slots", 0), reglages.get("taxi_slots", 0), "API Sleeper"
    else:
        ligue = pd.read_csv(LIGUE).iloc[0]
        codes = ligue["roster_positions"].split(";")
        ir, taxi, source = int(ligue["settings.reserve_slots"]), int(ligue["settings.taxi_slots"]), str(LIGUE)
    inconnus = sorted({c for c in codes if c != BANC and c not in ADMISES})
    if inconnus:
        raise ValueError(f"Cases d'alignement inconnues : {inconnus}. Ajoute-les à ADMISES dans "
                         "regles_alignement.py.")
    return {
        "source": source,
        "cases": [{"case": c, "positions": ADMISES[c]} for c in codes if c != BANC],
        "banc": codes.count(BANC), "ir": int(ir), "taxi": int(taxi),
    }


def bornes_par_position(regles: dict) -> pd.DataFrame:
    """Pour chaque position : titulaires minimum (cases qui n'admettent qu'elle) et maximum (cases qui l'admettent)."""
    cases = regles["cases"]
    positions = [p for p in POSITIONS if any(p in c["positions"] for c in cases)]
    return pd.DataFrame({
        "minimum": [sum(c["positions"] == [p] for c in cases) for p in positions],
        "maximum": [sum(p in c["positions"] for c in cases) for p in positions],
    }, index=pd.Index(positions, name="position"))


def positions_joueur(joueur: dict) -> list[str]:
    """Positions où un joueur Sleeper peut être aligné : sa position et ses fantasy_positions, parmi QB, RB, WR, TE
    et, pour les ligues qui en ont, K et DEF. Les positions défensives individuelles (IDP) ne sont pas gérées."""
    candidates = [joueur.get("position"), *(joueur.get("fantasy_positions") or [])]
    return [p for p in POSITIONS + POSITIONS_SPECIALES if p in candidates]


def verifier_alignements(regles: dict, joueurs_sleeper: dict) -> pd.DataFrame:
    """Titulaires actuels des équipes (data/raw/roster_joueurs.csv) : chacun est-il admis dans sa case ? Rend une
    ligne par titulaire en anomalie, et une ligne par case laissée vide."""
    titulaires = pd.read_csv(ROSTER_JOUEURS, dtype={"player_id": str})
    titulaires = titulaires[titulaires["statut"] == "titulaire"]
    anomalies = []
    for _, t in titulaires.iterrows():
        admises = ADMISES.get(t["poste_alignement"], [])
        siennes = positions_joueur(joueurs_sleeper.get(t["player_id"], {"position": t["position"]}))
        if not set(siennes) & set(admises):
            anomalies.append({"roster_id": t["roster_id"], "case": t["poste_alignement"], "joueur": t["nom"],
                              "probleme": f"positions {siennes or [t['position']]} non admises"})
    attendu = pd.Series([c["case"] for c in regles["cases"]]).value_counts()
    for roster_id, groupe in titulaires.groupby("roster_id"):
        manque = attendu.sub(groupe["poste_alignement"].value_counts(), fill_value=0)
        for case, n in manque[manque > 0].items():
            anomalies.append({"roster_id": roster_id, "case": case, "joueur": "",
                              "probleme": f"{int(n)} case(s) vide(s)"})
    return pd.DataFrame(anomalies, columns=["roster_id", "case", "joueur", "probleme"])


def main():
    regles = lire_regles(api="--api" in sys.argv)
    cases = pd.DataFrame(regles["cases"])
    resume = (cases.groupby("case", sort=False).agg(nombre=("case", "size"), positions=("positions", "first"))
              .reset_index())
    resume["case"] = resume["case"].map(lambda c: LIBELLES.get(c, c))
    resume["positions"] = resume["positions"].map("/".join)

    print(f"Règles d'alignement (source : {regles['source']})\n")
    print(f"{len(cases)} titulaires :")
    print(resume.to_string(index=False))
    print(f"\nBanc : {regles['banc']} places · IR : {regles['ir']} · taxi : {regles['taxi']}")
    print("\nTitulaires par position (min = cases réservées, max = cases qui l'admettent) :")
    print(bornes_par_position(regles).to_string())

    joueurs_sleeper = charger_joueurs()
    hunter = joueurs_sleeper.get("12530")
    if hunter:
        print(f"\nExemple : Travis Hunter, position Sleeper {hunter.get('position')}, admis en "
              f"{'/'.join(positions_joueur(hunter))}.")

    anomalies = verifier_alignements(regles, joueurs_sleeper)
    titulaires = pd.read_csv(ROSTER_JOUEURS).query("statut == 'titulaire'")
    print(f"\nVérification sur les alignements actuels ({ROSTER_JOUEURS}, {titulaires['roster_id'].nunique()} "
          f"équipes, {len(titulaires)} titulaires) :")
    print("aucune anomalie" if anomalies.empty else anomalies.to_string(index=False))

    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    SORTIE.write_text(json.dumps(regles, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n→ {SORTIE}")


if __name__ == "__main__":
    main()
