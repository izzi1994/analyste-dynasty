"""Affiche l'effectif d'une équipe de la ligue Sleeper.

Utilisation :
    python equipe.py                  # équipe par défaut : Twin Towers
    python equipe.py "Strib club"     # n'importe quelle équipe (nom d'équipe ou pseudo)
"""

import json
import sys
import time
from pathlib import Path

import requests

from contexte import LIGUE_DEFAUT as LEAGUE_ID, league_id  # ligue courante (multi-utilisateur)
API = "https://api.sleeper.app/v1"
EQUIPE_PAR_DEFAUT = "Twin Towers"

# La liste de tous les joueurs NFL est lourde (plusieurs Mo) : Sleeper demande
# de ne pas la télécharger plus d'une fois par jour. On la garde donc en cache.
CACHE_JOUEURS = Path(__file__).parent / "data" / "players_nfl.json"
DUREE_CACHE = 24 * 60 * 60  # 1 jour, en secondes

NOMS_POSTES = {"WRRB_FLEX": "W/R", "SUPER_FLEX": "SFLEX", "REC_FLEX": "W/T"}


def get_json(url):
    reponse = requests.get(url, timeout=30)
    reponse.raise_for_status()
    return reponse.json()


def charger_joueurs():
    """Renvoie le dictionnaire {player_id: infos}, depuis le cache s'il est récent."""
    if CACHE_JOUEURS.exists() and time.time() - CACHE_JOUEURS.stat().st_mtime < DUREE_CACHE:
        return json.loads(CACHE_JOUEURS.read_text())
    print("Téléchargement de la base des joueurs NFL (une fois par jour)...")
    joueurs = get_json(f"{API}/players/nfl")
    CACHE_JOUEURS.parent.mkdir(exist_ok=True)
    CACHE_JOUEURS.write_text(json.dumps(joueurs))
    return joueurs


def trouver_roster(recherche):
    """Trouve le roster dont le nom d'équipe ou le pseudo du propriétaire correspond."""
    utilisateurs = get_json(f"{API}/league/{league_id()}/users")
    rosters = get_json(f"{API}/league/{league_id()}/rosters")
    par_id = {u["user_id"]: u for u in utilisateurs}

    for roster in rosters:
        proprio = par_id.get(roster["owner_id"]) or {}
        pseudo = proprio.get("display_name", "")
        nom_equipe = (proprio.get("metadata") or {}).get("team_name") or pseudo
        if recherche.lower() in (nom_equipe.lower(), pseudo.lower()):
            return roster, nom_equipe, pseudo
    noms = sorted(((par_id.get(r["owner_id"]) or {}).get("metadata") or {}).get("team_name", "?") for r in rosters)
    sys.exit(f"Équipe « {recherche} » introuvable. Équipes de la ligue : {', '.join(noms)}")


def decrire(joueurs, pid):
    """Une ligne lisible pour un joueur : nom, poste, équipe NFL, âge."""
    j = joueurs.get(pid)
    if j is None:
        return f"{'?':<4} joueur inconnu ({pid})"
    if j.get("position") == "DEF":
        return f"{'DEF':<4} {pid} (défense)"
    nom = f"{j.get('first_name', '')} {j.get('last_name', '')}".strip()
    equipe_nfl = j.get("team") or "FA"
    age = f"{j['age']} ans" if j.get("age") else ""
    blessure = f"  [{j['injury_status']}]" if j.get("injury_status") else ""
    return f"{j.get('position', '?'):<4} {nom:<26} {equipe_nfl:<4} {age}{blessure}"


def main():
    recherche = sys.argv[1] if len(sys.argv) > 1 else EQUIPE_PAR_DEFAUT
    roster, nom_equipe, pseudo = trouver_roster(recherche)
    ligue = get_json(f"{API}/league/{league_id()}")
    joueurs = charger_joueurs()

    s = roster["settings"]
    points = s.get("fpts", 0) + s.get("fpts_decimal", 0) / 100
    print(f"{nom_equipe} (@{pseudo}) — bilan {s['wins']}-{s['losses']}, {points:.2f} pts\n")

    # Les titulaires suivent l'ordre des postes de la ligue (QB, RB, RB, WR...).
    postes = [p for p in ligue["roster_positions"] if p != "BN"]
    print("TITULAIRES")
    for poste, pid in zip(postes, roster["starters"]):
        etiquette = NOMS_POSTES.get(poste, poste)
        print(f"  {etiquette:<6} {decrire(joueurs, pid) if pid != '0' else '(vide)'}")

    # Le banc = tout l'effectif, moins les titulaires, l'IR et le taxi squad.
    reserve = roster.get("reserve") or []
    taxi = roster.get("taxi") or []
    exclus = set(roster["starters"]) | set(reserve) | set(taxi)
    banc = [pid for pid in roster["players"] if pid not in exclus]

    for titre, liste in (("BANC", banc), ("RÉSERVE (IR)", reserve), ("TAXI", taxi)):
        if not liste:
            continue
        print(f"\n{titre}")
        ordre = {"QB": 0, "RB": 1, "WR": 2, "TE": 3}
        liste = sorted(liste, key=lambda pid: (ordre.get((joueurs.get(pid) or {}).get("position"), 9),
                                               (joueurs.get(pid) or {}).get("last_name", "")))
        for pid in liste:
            print(f"         {decrire(joueurs, pid)}")

    print(f"\nTotal : {len(roster['players'])} joueurs")


if __name__ == "__main__":
    main()
