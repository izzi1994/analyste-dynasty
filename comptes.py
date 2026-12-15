"""Accès multi-utilisateur à Sleeper : utilisateur par son nom, ses ligues NFL de la saison, ligue supportée ou non.

Utilisé par la page d'accueil d'app_war.py. Chaque erreur prévue lève ErreurCompte avec un message à afficher tel
quel : nom introuvable, aucune ligue NFL cette saison, ligue introuvable, utilisateur absent de la ligue, ligue non
supportée.

Ligues supportées : cases QB, RB, WR, TE, les FLEX offensives, K et DEF ; au moins une semaine jouée (le WAR se
calcule sur les semaines terminées). Le WAR ne porte que sur QB, RB, WR et TE ; K et DEF sont seulement alignés par
l'optimiseur (projections Sleeper). Non supportées : les ligues avec des joueurs défensifs individuels (IDP : DL,
LB, DB, IDP_FLEX), et celles dont la saison n'a pas commencé (draft à venir ou en cours, aucune semaine jouée).
Une ligue best ball est supportée pour le WAR ; Sleeper y aligne lui-même les joueurs, la page Alignement le dit.
"""

import requests

from regles_alignement import ADMISES, BANC, CASES_IDP

API = "https://api.sleeper.app/v1"


class ErreurCompte(Exception):
    """Erreur prévue (nom introuvable, aucune ligue, ligue non supportée…) : son message s'affiche tel quel."""


def _get(url: str):
    """Réponse JSON de Sleeper ; None si la ressource n'existe pas (404 pour une ligue, « null » pour un nom)."""
    try:
        reponse = requests.get(url, timeout=15)
        if reponse.status_code == 404:
            return None
        reponse.raise_for_status()
    except requests.RequestException as erreur:
        raise ErreurCompte(f"Sleeper ne répond pas pour le moment ({erreur.__class__.__name__}). Réessaie dans "
                           "quelques instants.") from erreur
    return reponse.json()


def saison_nfl() -> str:
    """Saison NFL en cours selon Sleeper (ex. « 2026 »)."""
    return str(_get(f"{API}/state/nfl")["season"])


def utilisateur(nom: str) -> dict:
    """user_id, username et display_name d'un nom d'utilisateur Sleeper (sans tenir compte des majuscules)."""
    nom = nom.strip().lstrip("@")
    if not nom:
        raise ErreurCompte("Entre ton nom d'utilisateur Sleeper.")
    u = _get(f"{API}/user/{requests.utils.quote(nom)}")
    if not u:  # Sleeper répond « null » à un nom inconnu
        raise ErreurCompte(f"Aucun compte Sleeper ne s'appelle « {nom} ». Vérifie l'orthographe : c'est le nom "
                           "d'utilisateur de ton profil Sleeper, pas le nom de ton équipe.")
    return {"user_id": str(u["user_id"]), "username": u.get("username") or nom,
            "display_name": u.get("display_name") or u.get("username") or nom}


def ligues(user_id: str, saison: str) -> list[dict]:
    """Ligues NFL de l'utilisateur pour la saison, triées par nom. ErreurCompte s'il n'en a aucune."""
    resultat = _get(f"{API}/user/{user_id}/leagues/nfl/{saison}") or []
    if not resultat:
        raise ErreurCompte(f"Ce compte n'a aucune ligue NFL sur Sleeper pour la saison {saison}.")
    return sorted(resultat, key=lambda l: (l.get("name") or "").lower())


def ligue(league_id: str) -> dict:
    """Réglages d'une ligue par son identifiant. ErreurCompte si elle n'existe pas."""
    if not str(league_id).isdigit():
        raise ErreurCompte(f"« {league_id} » n'est pas un identifiant de ligue Sleeper.")
    l = _get(f"{API}/league/{league_id}")
    if not l:
        raise ErreurCompte(f"Aucune ligue Sleeper n'a l'identifiant {league_id}.")
    return l


def probleme(l: dict) -> str | None:
    """Pourquoi la ligue n'est pas supportée, en une phrase ; None si elle l'est."""
    nom = l.get("name") or l.get("league_id")
    if l.get("sport", "nfl") != "nfl":
        return f"« {nom} » n'est pas une ligue de football américain (NFL)."
    if l.get("status") in ("pre_draft", "drafting"):
        return (f"La saison de « {nom} » n'a pas commencé (repêchage à venir ou en cours) : il n'y a encore aucun "
                "match pour calculer le WAR.")
    if not (l.get("settings") or {}).get("last_scored_leg"):
        return f"« {nom} » n'a encore aucune semaine jouée : le WAR se calcule sur les semaines terminées."
    cases = set(l.get("roster_positions") or []) - {BANC}
    idp = sorted(cases & CASES_IDP)
    if idp:
        return (f"« {nom} » aligne des joueurs défensifs individuels ({', '.join(idp)}) : l'application ne gère que "
                "QB, RB, WR, TE, K et DEF.")
    inconnues = sorted(c for c in cases if c not in ADMISES)
    if inconnues:
        return f"« {nom} » utilise des cases d'alignement que l'application ne connaît pas ({', '.join(inconnues)})."
    return None


def membre(league_id: str, user_id: str) -> bool:
    """L'utilisateur a-t-il une équipe dans la ligue (propriétaire ou co-gérant) ?"""
    for r in _get(f"{API}/league/{league_id}/rosters") or []:
        if r.get("owner_id") == user_id or user_id in (r.get("co_owners") or []):
            return True
    return False


def best_ball(l: dict) -> bool:
    return bool((l.get("settings") or {}).get("best_ball"))
