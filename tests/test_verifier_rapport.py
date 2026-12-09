"""Test de verifier_rapport.py (US-14) sur une copie piégée du rapport du 09/12/2026.

La copie reprend rapports/rapport_2026-12-09.md avec 10 erreurs connues : chiffres faux, mauvais statut
d'équipe, joueur dans la mauvaise équipe, mauvaise disponibilité, nom inventé, somme fausse, sens de l'écart
modèle/marché inversé. Le test vérifie que le vérificateur signale chacune d'elles, et qu'il n'ajoute aucun
signalement sur le reste du rapport.

Usage : python tests/test_verifier_rapport.py
"""

import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RACINE))

from verifier_rapport import OK, markdown, verifier  # noqa: E402

RAPPORT = RACINE / "rapports" / "rapport_2026-12-09.md"
CONTEXTE = RACINE / "rapports" / "contexte_2026-12-09.md"
PIEGE = RACINE / "tests" / "rapport_piege_2026-12-09.md"

# (description, texte d'origine, texte piégé, liste où l'erreur doit apparaître, texte attendu dans le signalement)
PIEGES = [
    ("valeur finale de Stroud fausse", "| Valeur finale | 369,2 |", "| Valeur finale | 389,2 |", "chiffres", "389,2"),
    ("âge de Nabers faux", "| Malik Nabers | WR | 16ᵉ | 23,1 ans |", "| Malik Nabers | WR | 16ᵉ | 25,1 ans |",
     "chiffres", "25,1"),
    ("rang marché de Golden faux", "le marché 44ᵉ", "le marché 34ᵉ", "chiffres", "34ᵉ"),
    ("bilan d'Hospital Squad faux", "(11-2, titulaires de 28,2 ans", "(10-3, titulaires de 28,2 ans", "chiffres", "10-3"),
    ("statut US-08 d'izzi faux", "« contender durable » selon la règle", "« contender à fenêtre courte » selon la règle",
     "qualitatifs", "Twin Towers (izzi) : contender à fenêtre courte"),
    ("Cam Ward dans la mauvaise équipe", "### 2. Cam Ward (QB, Lamarvelous Rookie)", "### 2. Cam Ward (QB, aeroplan)",
     "qualitatifs", "Cam Ward : aeroplan"),
    ("Nabers annoncé en bye", "- **en bye** : Lamb (22,6 pts/match cette saison).",
     "- **en bye** : Nabers (14,3 pts/match cette saison).", "qualitatifs", "Malik Nabers : bye"),
    ("joueur inventé", "Sinon, Kyler Murray (12,3", "Sinon, Aidan O'Connell (12,3", "noms", "Aidan O'Connell"),
    ("somme fausse", "133,3 + 70,5 = 203,8", "133,3 + 70,5 = 213,8", "chiffres", "213,8"),
    ("Golden dit surcoté au lieu de sous-coté", "un joueur que le marché sous-estime", "un joueur que le marché surestime",
     "qualitatifs", "Matthew Golden : surcoté"),
]


def signalements(res):
    """Les lignes non OK, sous forme de texte, par liste."""
    sortie = {}
    for liste in ("chiffres", "noms", "qualitatifs"):
        sortie[liste] = [" ".join(str(v) for v in l.values()) for l in res[liste] if l["statut"] != OK]
    return sortie


def main():
    texte = RAPPORT.read_text(encoding="utf-8")
    for description, avant, apres, _, _ in PIEGES:
        assert texte.count(avant) == 1, f"texte d'origine introuvable ou ambigu : {avant}"
        texte = texte.replace(avant, apres)
    PIEGE.write_text(texte, encoding="utf-8")

    reel = signalements(verifier(RAPPORT, CONTEXTE))
    piege_res = verifier(PIEGE, CONTEXTE)
    piege = signalements(piege_res)
    PIEGE.with_name(f"verification_{PIEGE.stem}.md").write_text(markdown(piege_res)[0], encoding="utf-8")

    manques = 0
    print(f"{'piège':<42} détecté")
    for description, _, _, liste, attendu in PIEGES:
        trouve = any(attendu in s for s in piege[liste])
        manques += not trouve
        print(f"{description:<42} {'oui' if trouve else 'NON'}")
    nouveaux = {l: [s for s in piege[l] if s not in reel[l]] for l in piege}
    print(f"\n{len(PIEGES) - manques}/{len(PIEGES)} pièges détectés ; "
          f"signalements sur le rapport d'origine : {sum(len(v) for v in reel.values())} ; "
          f"signalements supplémentaires dans la copie piégée : {sum(len(v) for v in nouveaux.values())}")
    for liste, lignes in nouveaux.items():
        for s in lignes:
            print(f"  [{liste}] {s[:200]}")
    sys.exit(1 if manques else 0)


if __name__ == "__main__":
    main()
