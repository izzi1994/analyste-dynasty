"""Collecte les points de chaque semaine jouée et les transactions de la ligue Sleeper.

Fichiers produits dans data/raw/ (écrasés à chaque lancement) :
    points_semaines.csv  1 ligne par joueur, par équipe et par semaine jouée
    transactions.csv     1 ligne par mouvement (ajout, retrait, pick, FAAB) de chaque transaction

Utilisation :
    python collecte_saison.py
"""

from datetime import datetime

import pandas as pd

# Fonctions et constantes déjà écrites pour collecte.py (US-04 pour infos_joueur)
# et equipe.py (base des joueurs NFL avec son cache d'un jour).
from collecte import API, DOSSIER_RAW, get_json, infos_joueur, league_id
from equipe import charger_joueurs


def collecter_points(semaines, joueurs):
    """Matchups de chaque semaine → une ligne par joueur de chaque effectif."""
    lignes = []
    for semaine in semaines:
        for equipe in get_json(f"{API}/league/{league_id()}/matchups/{semaine}"):
            titulaires = set(equipe.get("starters") or []) - {"0"}  # "0" = case vide
            points_joueurs = equipe.get("players_points") or {}
            for pid in equipe.get("players") or []:
                lignes.append({
                    "semaine": semaine,
                    "roster_id": equipe["roster_id"],
                    "matchup_id": equipe.get("matchup_id"),  # vide si pas de match cette semaine
                    "points_equipe": equipe.get("points"),
                    "player_id": pid,
                    **infos_joueur(joueurs, pid),  # nom, position, equipe_nfl
                    "titulaire": pid in titulaires,
                    "points": points_joueurs.get(pid, 0),
                })
    return pd.DataFrame(lignes)


def lignes_transaction(t, joueurs):
    """Découpe une transaction en mouvements : un joueur ajouté/retiré, un pick ou du FAAB échangé."""
    commun = {
        "transaction_id": t["transaction_id"],
        "semaine": t.get("leg"),
        # Sleeper donne la date en millisecondes depuis 1970.
        "date": datetime.fromtimestamp(t["created"] / 1000).strftime("%Y-%m-%d %H:%M"),
        "type": t["type"],
        "statut": t["status"],
    }
    enchere = (t.get("settings") or {}).get("waiver_bid")
    vide = {"player_id": None, "nom": None, "position": None, "equipe_nfl": None}
    lignes = []

    # adds / drops : {player_id: roster_id de l'équipe qui reçoit / qui lâche}
    for mouvement, cle in (("ajout", "adds"), ("retrait", "drops")):
        for pid, roster_id in (t.get(cle) or {}).items():
            lignes.append({
                **commun,
                "roster_id": roster_id,
                "mouvement": mouvement,
                "player_id": pid,
                **infos_joueur(joueurs, pid),
                "enchere_faab": enchere if mouvement == "ajout" else None,
                "detail": None,
            })

    # Choix de draft : roster_id = équipe d'origine du pick, owner_id = équipe qui le reçoit.
    for pick in t.get("draft_picks") or []:
        lignes.append({
            **commun,
            "roster_id": pick["owner_id"],
            "mouvement": "pick",
            **vide,
            "enchere_faab": None,
            "detail": f"{pick['season']} R{pick['round']} (origine roster {pick['roster_id']}, "
                      f"cédé par roster {pick['previous_owner_id']})",
        })

    # Budget FAAB échangé dans un trade.
    for budget in t.get("waiver_budget") or []:
        lignes.append({
            **commun,
            "roster_id": budget["receiver"],
            "mouvement": "faab",
            **vide,
            "enchere_faab": None,
            "detail": f"{budget['amount']} $ reçus de roster {budget['sender']}",
        })
    return lignes


def collecter_transactions(semaines, joueurs):
    """Transactions de chaque semaine (y compris l'intersaison, rangée en semaine 1)."""
    lignes = []
    for semaine in semaines:
        for t in get_json(f"{API}/league/{league_id()}/transactions/{semaine}"):
            lignes.extend(lignes_transaction(t, joueurs))
    df = pd.DataFrame(lignes)
    return df.sort_values(["date", "transaction_id"], kind="stable") if not df.empty else df


def main():
    ligue = get_json(f"{API}/league/{league_id()}")
    s = ligue["settings"]
    debut = s.get("start_week", 1)
    # last_scored_leg = dernière semaine terminée ; leg = semaine en cours.
    derniere_jouee = s.get("last_scored_leg") or 0
    semaine_en_cours = max(s.get("leg") or 0, derniere_jouee)
    joueurs = charger_joueurs()

    df_points = collecter_points(range(debut, derniere_jouee + 1), joueurs)
    df_transactions = collecter_transactions(range(1, semaine_en_cours + 1), joueurs)

    DOSSIER_RAW.mkdir(parents=True, exist_ok=True)
    print(f"Ligue : {ligue['name']} (saison {ligue['season']}), semaines jouées {debut} à {derniere_jouee}")
    for nom, df in (("points_semaines.csv", df_points), ("transactions.csv", df_transactions)):
        df.to_csv(DOSSIER_RAW / nom, index=False, encoding="utf-8")
        print(f"  {nom:<20} {len(df):>5} lignes, {len(df.columns):>3} colonnes")
    print(f"Fichiers enregistrés dans {DOSSIER_RAW}")


if __name__ == "__main__":
    main()
