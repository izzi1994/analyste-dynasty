"""Affiche le nom d'une ligue Sleeper et la liste de ses équipes."""

import requests

LEAGUE_ID = "1392909076324679680"
API = "https://api.sleeper.app/v1"


def get_json(url):
    """Appelle l'API Sleeper et renvoie la réponse sous forme de dictionnaire/liste Python."""
    reponse = requests.get(url, timeout=10)
    reponse.raise_for_status()  # déclenche une erreur si la requête a échoué
    return reponse.json()


def main():
    ligue = get_json(f"{API}/league/{LEAGUE_ID}")
    if ligue is None:
        print(f"Aucune ligue trouvée avec l'ID {LEAGUE_ID}")
        return

    utilisateurs = get_json(f"{API}/league/{LEAGUE_ID}/users")
    rosters = get_json(f"{API}/league/{LEAGUE_ID}/rosters")

    # On associe chaque user_id à son utilisateur pour retrouver le propriétaire de chaque roster
    par_id = {u["user_id"]: u for u in utilisateurs}

    print(f"Ligue : {ligue['name']} (saison {ligue['season']})")
    print(f"Nombre d'équipes : {len(rosters)}\n")

    for roster in sorted(rosters, key=lambda r: r["roster_id"]):
        proprio = par_id.get(roster["owner_id"])
        if proprio:
            pseudo = proprio["display_name"]
            nom_equipe = (proprio.get("metadata") or {}).get("team_name") or pseudo
        else:
            pseudo, nom_equipe = "-", "(équipe orpheline)"
        print(f"{roster['roster_id']:>2}. {nom_equipe}  — @{pseudo}")


if __name__ == "__main__":
    main()
