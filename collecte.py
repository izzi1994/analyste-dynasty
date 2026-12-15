"""Collecte les données brutes de la ligue Sleeper et les sauvegarde en CSV dans data/raw/.

Fichiers produits (écrasés à chaque lancement) :
    ligue.csv           1 ligne      : infos, réglages et barème de la ligue
    gerants.csv         1 par gérant : user_id, pseudo, nom d'équipe...
    rosters.csv         1 par équipe : bilan, points, nombre de joueurs...
    roster_joueurs.csv  1 par joueur : nom, poste, équipe NFL, équipe fantasy et statut

Utilisation :
    python collecte.py
"""

import time
from pathlib import Path

import pandas as pd
import requests

# La base des joueurs NFL (avec son cache d'un jour) est déjà gérée dans equipe.py.
from equipe import charger_joueurs

from contexte import LIGUE_DEFAUT as LEAGUE_ID, Chemin, league_id  # ligue courante (multi-utilisateur)
API = "https://api.sleeper.app/v1"
DOSSIER_RAW = Chemin("raw")  # data/raw, ou data/ligues/<league_id>/raw pour une autre ligue


def get_json(url, essais=3):
    """Appelle l'API Sleeper et renvoie la réponse sous forme de dictionnaire/liste Python. Un délai dépassé ou une
    erreur réseau est retenté (essais fois en tout, 1 puis 2 secondes d'attente) : un chargement de la saison fait
    des dizaines d'appels, et Sleeper ne répond pas toujours du premier coup."""
    for essai in range(1, essais + 1):
        try:
            reponse = requests.get(url, timeout=15)
            reponse.raise_for_status()  # déclenche une erreur si la requête a échoué
            return reponse.json()
        except (requests.ConnectionError, requests.Timeout):
            if essai == essais:
                raise
            time.sleep(essai)


def points(settings, cle):
    """Sleeper découpe les points en deux entiers : fpts=1866 et fpts_decimal=58 → 1866.58."""
    return settings.get(cle, 0) + settings.get(f"{cle}_decimal", 0) / 100


def collecter_ligue():
    """Ligue → DataFrame d'une ligne. Renvoie aussi le JSON brut (on a besoin de roster_positions)."""
    ligue = get_json(f"{API}/league/{league_id()}")
    # json_normalize aplatit les dictionnaires imbriqués : settings → settings.type, settings.num_teams...
    df = pd.json_normalize(ligue)
    # On retire les champs du chat de la ligue (dernier message, son auteur...), inutiles ici.
    df = df.drop(columns=[c for c in df.columns if c.startswith("last_")])
    # Une case CSV ne peut pas contenir une liste : on la transforme en texte "QB;RB;RB;...".
    df["roster_positions"] = ";".join(ligue["roster_positions"])
    return df, ligue


def collecter_gerants():
    """Gérants → DataFrame d'une ligne par gérant."""
    users = get_json(f"{API}/league/{league_id()}/users")
    df = pd.json_normalize(users)
    df = df.rename(columns={"metadata.team_name": "team_name"})
    # Si personne n'a choisi de nom d'équipe, la colonne n'existe pas : on la crée vide.
    if "team_name" not in df.columns:
        df["team_name"] = None
    colonnes_principales = ["user_id", "display_name", "team_name", "is_owner"]
    autres = [c for c in df.columns if c not in colonnes_principales]
    return df[colonnes_principales + autres]


def infos_joueur(joueurs, pid):
    """Nom, poste et équipe NFL d'un joueur à partir de son identifiant Sleeper."""
    j = joueurs.get(pid) or {}
    if j.get("position") == "DEF":
        # Les défenses ont pour identifiant le sigle de l'équipe (ex. "LAC").
        return {"nom": f"Défense {pid}", "position": "DEF", "equipe_nfl": pid}
    nom = j.get("full_name") or f"{j.get('first_name', '')} {j.get('last_name', '')}".strip()
    return {
        "nom": nom or None,  # vide si le joueur est absent de la base
        "position": j.get("position"),
        "equipe_nfl": j.get("team") or ("FA" if j else None),  # FA = agent libre
    }


def collecter_rosters(roster_positions, joueurs):
    """Rosters → 2 DataFrames : une ligne par équipe, et une ligne par joueur possédé."""
    rosters = get_json(f"{API}/league/{league_id()}/rosters")
    # Les titulaires sont dans l'ordre des cases d'alignement, sans les cases de banc (BN).
    cases_titulaires = [p for p in roster_positions if p != "BN"]

    lignes_equipes = []
    lignes_joueurs = []
    for r in rosters:
        s = r["settings"]
        reserve = r.get("reserve") or []
        taxi = r.get("taxi") or []
        players = r.get("players") or []
        starters = r.get("starters") or []
        metadata = r.get("metadata") or {}

        lignes_equipes.append({
            "roster_id": r["roster_id"],
            "owner_id": r["owner_id"],
            "co_owners": ";".join(r.get("co_owners") or []),  # co-gérants (user_id séparés par ;)
            "wins": s.get("wins", 0),
            "losses": s.get("losses", 0),
            "ties": s.get("ties", 0),
            "fpts": points(s, "fpts"),
            "fpts_against": points(s, "fpts_against"),
            "ppts": points(s, "ppts"),
            "waiver_budget_used": s.get("waiver_budget_used", 0),
            "record": metadata.get("record"),
            "streak": metadata.get("streak"),
            "nb_joueurs": len(players),
            "nb_ir": len(reserve),
            "nb_taxi": len(taxi),
        })

        # Case d'alignement de chaque titulaire ; "0" = case laissée vide, on l'ignore.
        poste_de = {pid: case for case, pid in zip(cases_titulaires, starters) if pid != "0"}
        for pid in players:
            if pid in poste_de:
                statut = "titulaire"
            elif pid in reserve:
                statut = "ir"
            elif pid in taxi:
                statut = "taxi"
            else:
                statut = "banc"
            lignes_joueurs.append({
                "roster_id": r["roster_id"],
                "player_id": pid,
                **infos_joueur(joueurs, pid),  # ajoute les colonnes nom, position, equipe_nfl
                "statut": statut,
                "poste_alignement": poste_de.get(pid),
            })

    return pd.DataFrame(lignes_equipes), pd.DataFrame(lignes_joueurs)


def main():
    df_ligue, ligue = collecter_ligue()
    df_gerants = collecter_gerants()
    joueurs = charger_joueurs()
    df_rosters, df_roster_joueurs = collecter_rosters(ligue["roster_positions"], joueurs)

    DOSSIER_RAW.mkdir(parents=True, exist_ok=True)
    fichiers = {
        "ligue.csv": df_ligue,
        "gerants.csv": df_gerants,
        "rosters.csv": df_rosters,
        "roster_joueurs.csv": df_roster_joueurs,
    }
    print(f"Ligue : {ligue['name']} (saison {ligue['season']})")
    for nom, df in fichiers.items():
        df.to_csv(DOSSIER_RAW / nom, index=False, encoding="utf-8")
        print(f"  {nom:<20} {len(df):>4} lignes, {len(df.columns):>3} colonnes")
    print(f"Fichiers enregistrés dans {DOSSIER_RAW}")


if __name__ == "__main__":
    main()
