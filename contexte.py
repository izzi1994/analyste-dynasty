"""Ligue et utilisateur courants : l'application sert n'importe quelle ligue Sleeper (multi-utilisateur).

Sans contexte (scripts en ligne de commande), c'est la ligue d'izzi, comme avant : ses fichiers restent dans data/.
Dans l'application, chaque exécution de la page active la ligue et l'utilisateur choisis (activer) ; les fichiers
d'une autre ligue vont dans data/ligues/<league_id>/, avec la même arborescence (raw/, clean/, processed/).

Le contexte est une ContextVar : chaque session Streamlit tourne dans son propre fil d'exécution, deux visiteurs sur
deux ligues différentes ne se mélangent donc pas. Les chemins des modules (Chemin) sont résolus à chaque usage, dans
le dossier de la ligue courante.
"""

import os
import shutil
import threading
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from pathlib import Path

RACINE = Path(__file__).parent
DOSSIER_LIGUES = RACINE / "data" / "ligues"  # fichiers des ligues autres que celle d'izzi
LIGUE_DEFAUT = "1328439004818853888"  # Dynasty pour les nazzes, la ligue d'izzi
PSEUDO_DEFAUT = "izzi"


@dataclass(frozen=True)
class Contexte:
    league_id: str
    user_id: str | None  # None : l'utilisateur est retrouvé par son pseudo (scripts, ligue d'izzi)
    pseudo: str          # nom affiché Sleeper (display_name)


_courant: ContextVar[Contexte | None] = ContextVar("ligue_courante", default=None)


def courant() -> Contexte:
    return _courant.get() or Contexte(LIGUE_DEFAUT, None, PSEUDO_DEFAUT)


def league_id() -> str:
    return courant().league_id


def dossier_ligue() -> Path:
    """data/ pour la ligue d'izzi (comme les scripts), data/ligues/<league_id>/ pour une autre."""
    lid = league_id()
    return RACINE / "data" if lid == LIGUE_DEFAUT else DOSSIER_LIGUES / lid


_nettoyage_fait = False
_verrou_nettoyage = threading.Lock()


def nettoyer_ligues() -> int:
    """Supprime data/ligues/ (fichiers des autres ligues) une seule fois par processus, au démarrage de
    l'application : sans ça, les ligues ouvertes s'y accumulent jusqu'au redémarrage du serveur. Ce module reste en
    mémoire d'une exécution de la page à l'autre : les appels suivants ne font rien, et ne touchent donc jamais aux
    fichiers d'une ligue en cours d'utilisation. Les données de la ligue d'izzi (data/) ne sont pas concernées.
    Rend le nombre de dossiers de ligue supprimés."""
    global _nettoyage_fait
    with _verrou_nettoyage:
        if _nettoyage_fait:
            return 0
        _nettoyage_fait = True
        nombre = sum(1 for d in DOSSIER_LIGUES.iterdir() if d.is_dir()) if DOSSIER_LIGUES.is_dir() else 0
        shutil.rmtree(DOSSIER_LIGUES, ignore_errors=True)
        return nombre


def activer(league_id: str, user_id: str | None, pseudo: str) -> None:
    """Ligue et utilisateur de l'exécution en cours (application : au début de chaque exécution de la page)."""
    _courant.set(Contexte(str(league_id), None if user_id is None else str(user_id), pseudo))


@contextmanager
def ligue(league_id: str, user_id: str | None = None, pseudo: str = PSEUDO_DEFAUT):
    """with ligue(...) : le temps d'un bloc (tests, scripts)."""
    jeton = _courant.set(Contexte(str(league_id), None if user_id is None else str(user_id), pseudo))
    try:
        yield
    finally:
        _courant.reset(jeton)


class Chemin(os.PathLike):
    """Chemin relatif au dossier de la ligue courante, résolu à chaque usage : pd.read_csv(Chemin(...)),
    .exists(), .stat(), .parent.mkdir(), / "nom", f"{chemin}" se comportent comme avec un Path."""

    def __init__(self, relatif: str):
        self.relatif = relatif

    def resoudre(self) -> Path:
        return dossier_ligue() / self.relatif

    def __fspath__(self) -> str:
        return str(self.resoudre())

    def __str__(self) -> str:
        return str(self.resoudre())

    def __format__(self, spec: str) -> str:
        return format(str(self), spec)

    def __repr__(self) -> str:
        return f"Chemin({self.relatif!r} → {self.resoudre()})"

    def __truediv__(self, autre) -> "Chemin":
        return Chemin(f"{self.relatif}/{autre}")

    def __getattr__(self, nom):  # exists, stat, parent, mkdir, read_text, write_text, name…
        return getattr(self.resoudre(), nom)
