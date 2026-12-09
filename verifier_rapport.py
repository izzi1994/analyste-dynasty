"""Vérifie un rapport hebdomadaire contre les données qui ont servi à le produire (US-14).

Le script lit un rapport (rapports/rapport_AAAA-MM-JJ.md) et son fichier de contexte
(rapports/contexte_AAAA-MM-JJ.md, produit par rapport.py), puis :

1. **chiffres** : il extrait chaque chiffre du rapport, trouve le joueur ou l'équipe dont il parle
   (le plus proche dans la phrase, puis la cellule, la rangée, la puce parente, le titre de la section,
   et enfin l'équipe du rapport) et vérifie que ce chiffre existe dans les données de ce joueur ou de
   cette équipe, à l'arrondi près. Les sommes (« a + b = c »), les écarts en % et les différences
   (« +68 de valeur modèle ») sont recalculés ;
2. **noms** : il vérifie que chaque joueur et chaque équipe cités existent dans les données ;
3. **affirmations sans chiffre** : statut US-08 d'une équipe (« contender durable »...), disponibilité
   d'un joueur (« Out », « en bye »...), équipe et position d'un joueur, joueur sous-coté ou surcoté par le
   marché, échanges ouverts ou fermés, qualification pour les playoffs, superlatifs (« la plus active en
   échange », « les plus jeunes »...) et transactions citées (« acquis en semaine 12 »).

Les données : le fichier de contexte d'abord ; pour ce qui n'y est pas (rang dans la ligue des titulaires
d'izzi, années pondérées, niveau du remplaçant), data/processed/valeur_ligue.csv (US-11). La colonne
« source » dit d'où vient la valeur : un chiffre trouvé seulement dans le CSV est juste, mais le rapport
n'aurait pas dû le connaître, puisque le gabarit interdit de sortir du contexte.

Tolérance : un chiffre est accepté s'il est égal à la donnée à la précision du rapport et à celle de la
donnée près (ex. « 260,8 » dans le rapport pour « valeur 261 » dans le contexte, ou « 15 ans » pour 14,6).

Statuts :
    OK           la donnée existe et correspond ;
    différent    le joueur ou l'équipe a bien une donnée de ce type, mais la valeur ne correspond pas ;
    introuvable  aucune donnée de ce type pour les joueurs et équipes cités (ou nom inconnu).

Ne sont pas vérifiés : dates, années, numéros de semaine, numéros de liste et de titre, seuils
(« moins de 15 % ») et intervalles (« 120-190 »). Les nombres écrits en lettres non plus.

Usage :
    python verifier_rapport.py rapports/rapport_2026-12-09.md
    python verifier_rapport.py RAPPORT [--contexte CONTEXTE] [--sortie FICHIER] [--equipe izzi]

Sortie : un tableau markdown (par défaut verification_<nom du rapport>.md, à côté du rapport) et un
résumé à l'écran. Code de sortie 1 si un chiffre, un nom ou une affirmation est différent ou introuvable.
"""

from __future__ import annotations

import argparse
import itertools
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

RACINE = Path(__file__).resolve().parent
VALEURS = RACINE / "data" / "processed" / "valeur_ligue.csv"
CONTEXTE, CSV, CALCUL = "contexte", "valeur_ligue.csv", "calcul"
OK, DIFFERENT, INTROUVABLE = "OK", "différent", "introuvable"

POSITIONS = ["QB", "RB", "WR", "TE"]
SUFFIXES_NOM = {"Jr.", "Sr.", "II", "III", "IV", "V"}
STATUTS_US08 = ["contender à fenêtre courte", "contender durable", "reconstruction engagée", "reconstruction à lancer"]

# Colonnes des tableaux du contexte -> nom du champ.
COLONNES = {
    "rang": "rang", "joueur": "nom", "pos": "pos", "âge": "age", "valeur": "valeur", "val. modèle": "valeur_modele",
    "val. marché": "valeur_marche", "rang modèle": "rang_modele", "rang marché": "rang_marche",
    "pts/match 2027": "ppm_2027", "pts/match saison": "ppm_saison", "matchs": "matchs",
    "pts moy. 3 dern. sem.": "pts3", "statut": "statut", "case": "case", "équipe": "equipe",
    "écart (marché − modèle)": "ecart", "place": "place", "bilan": "bilan", "points": "points",
    "âge titulaires": "age_titulaires", "valeur roster": "valeur_roster", "rang valeur": "rang_valeur",
    "valeur choix": "valeur_choix", "rang choix": "rang_choix", "échanges cette saison": "echanges",
    "années pondérées": "annees_ponderees",
}
# Colonnes de valeur_ligue.csv -> champ (ajoutées seulement si le contexte ne les donne pas).
COLONNES_CSV = {
    "rang": "rang", "age": "age", "valeur": "valeur", "valeur_modele": "valeur_modele",
    "valeur_marche": "valeur_marche", "rang_modele": "rang_modele", "rang_marche": "rang_marche",
    "ppm_projete_2027": "ppm_2027", "annees_ponderees": "annees_ponderees", "position": "pos",
}
LIBELLES = {
    "rang": "rang ligue", "age": "âge", "valeur": "valeur", "valeur_modele": "valeur modèle",
    "valeur_marche": "valeur marché", "rang_modele": "rang modèle", "rang_marche": "rang marché",
    "ppm_2027": "pts/match 2027", "ppm_saison": "pts/match saison", "matchs": "matchs",
    "pts3": "pts moy. 3 dern. sem.", "ecart": "écart marché − modèle", "place": "place", "bilan": "bilan",
    "points": "points", "age_titulaires": "âge des titulaires", "valeur_roster": "valeur du roster",
    "rang_valeur": "rang valeur roster", "valeur_choix": "valeur des choix", "rang_choix": "rang choix",
    "echanges": "échanges cette saison", "annees_ponderees": "années pondérées",
    "rang_age": "rang d'âge (1 = plus jeune)", "nb_valeur_0": "joueurs à valeur 0", "nb_top20": "joueurs du top 20",
    **{f"rang_{p}": f"rang {p}" for p in POSITIONS},
}

RANGS = ["rang", "rang_modele", "rang_marche", "place", "rang_valeur", "rang_choix", "rang_age"] + \
        [f"rang_{p}" for p in POSITIONS]
VALEURS_ = ["valeur", "valeur_modele", "valeur_marche", "valeur_roster", "valeur_choix"]
ENTIERS = RANGS + ["matchs", "echanges", "nb_valeur_0", "nb_top20"]
CHAMPS_PAR_TYPE = {
    "age": ["age", "age_titulaires"],
    "ppm": ["ppm_2027", "ppm_saison"],
    "pts3": ["pts3"],
    "pts_semaine": [],                  # points d'une semaine précise : absents des données
    "matchs": ["matchs"],
    "points": ["points"],
    "annees": ["annees_ponderees"],
    "valeur": VALEURS_,
    "valeur_finale": ["valeur"],
    "valeur_modele": ["valeur_modele"],
    "valeur_marche": ["valeur_marche"],
    "rang": RANGS,
    "concept": [],
    "echanges": ["echanges"],                      # remplaçant, courbe d'âge : données globales seulement
    "generique": VALEURS_ + ["ppm_2027", "ppm_saison", "pts3", "age", "age_titulaires", "matchs", "points",
                             "annees_ponderees", "ecart", "echanges", "nb_valeur_0", "nb_top20"] + RANGS,
}

# Mots à majuscule qui ne sont pas des noms (début de phrase, en-têtes, termes de fantasy).
MOTS_COURANTS = set("""
Le La Les L' Un Une Des Du De D' En Au Aux À Il Elle Ils On Ce Cet Cette C'est Ces Son Sa Ses Leur Notre Nos
Pour Pourquoi Par Pas Sinon Seul Seuls Si Mais Et Ou Aucune Aucun Avec Sans Sur Dans Rang Valeur Âge Pts Joueur
Pos. Case Aligné Proposition Chiffres Gain Risque Attention Bilan Superflex Sleeper FantasyPros Ensemble Rapport
Rédigé Forces Faiblesses Limites Blessures Choix Avis Petits Joueurs Priorité Roster Qualifié Deux Trois Quatre
Cinq Années Exemple Repères Lire Données Plus Moins Ne Qui Que Quand Comme Voir Contexte Meilleur Meilleure
Hebdomadaire Semaine Saison Ligue Playoffs Draft Out Questionable Doubtful
""".split())


# ---------------------------------------------------------------------------------------------------------------
# Lecture du texte
# ---------------------------------------------------------------------------------------------------------------

def normaliser(texte):
    """Espaces insécables, guillemets et apostrophes uniformes : « O » et “O” deviennent "O"."""
    texte = texte.replace(" ", " ").replace(" ", " ").replace("’", "'")
    texte = re.sub(r"«\s*", '"', texte)
    texte = re.sub(r"\s*»", '"', texte)
    return texte.replace("“", '"').replace("”", '"')


def nettoyer(texte):
    """Retire la mise en forme markdown (gras, italique, code)."""
    return re.sub(r"\*+|`", "", normaliser(texte))


def lire_nombre(texte):
    """'1978,6' ou '1978.6' -> (1978.6, 1 décimale)."""
    t = texte.strip().replace(",", ".")
    return float(t), (len(t.split(".")[1]) if "." in t else 0)


def fr(valeur, decimales=None):
    """Nombre à la française : 1978,6."""
    if not isinstance(valeur, float):
        return str(valeur)
    if decimales is None:
        decimales = 0 if valeur == int(valeur) else 2
    return f"{valeur:.{decimales}f}".replace(".", ",")


def cellules(ligne):
    return [c.strip() for c in ligne.strip().strip("|").split("|")]


def est_separateur(ligne):
    return bool(re.match(r"^\|[\s:|-]+\|$", ligne.strip()))


def tableaux(lignes):
    """Chaque tableau markdown : (titre de niveau 2, titre de niveau 3, en-têtes, rangées)."""
    h2 = h3 = ""
    i = 0
    while i < len(lignes):
        ligne = lignes[i]
        if ligne.startswith("## "):
            h2, h3 = ligne[3:].strip(), ""
        elif ligne.startswith("### "):
            h3 = ligne[4:].strip()
        elif ligne.strip().startswith("|") and i + 1 < len(lignes) and est_separateur(lignes[i + 1]):
            entetes, rangees = cellules(ligne), []
            i += 2
            while i < len(lignes) and lignes[i].strip().startswith("|"):
                rangees.append(cellules(lignes[i]))
                i += 1
            yield h2, h3, entetes, rangees
            continue
        i += 1


# ---------------------------------------------------------------------------------------------------------------
# Les données : joueurs, équipes et faits de la ligue
# ---------------------------------------------------------------------------------------------------------------

@dataclass
class Donnee:
    valeur: object            # float ou texte
    decimales: int | None     # précision de la donnée ; None = valeur exacte (CSV)
    source: str


@dataclass
class Entite:
    nom: str
    genre: str                # "joueur" ou "equipe"
    champs: dict = field(default_factory=dict)

    def ajouter(self, champ, texte, source):
        """Ajoute un champ lu dans un tableau, sans écraser une valeur déjà connue."""
        if champ in self.champs or texte is None:
            return
        if isinstance(texte, float):
            self.champs[champ] = Donnee(texte, None, source)
            return
        texte = nettoyer(str(texte)).strip()
        if texte in ("—", "nan"):
            return
        if re.fullmatch(r"-?\d+(?:[.,]\d+)?", texte):
            valeur, decimales = lire_nombre(texte)
            self.champs[champ] = Donnee(valeur, decimales, source)
        elif texte or champ == "dispo":           # dispo vide = aucune blessure signalée
            self.champs[champ] = Donnee(texte, None, source)

    def get(self, champ):
        d = self.champs.get(champ)
        return None if d is None else d.valeur


class Donnees:
    def __init__(self):
        self.entites: dict[str, Entite] = {}
        self.globales: dict[str, Donnee] = {}
        self.transactions: list[str] = []
        self.autres_noms: set[str] = set()     # cités dans les transactions, sans statistiques
        self.alias: dict[str, str] = {}
        self.partiels: set[str] = set()
        self.motif = None

    # -- construction ------------------------------------------------------------------------------------------

    def entite(self, nom, genre):
        nom = nettoyer(nom).strip()
        if nom not in self.entites:
            self.entites[nom] = Entite(nom, genre)
        return self.entites[nom]

    def equipes(self):
        return [e for e in self.entites.values() if e.genre == "equipe"]

    def equipe_dans(self, texte):
        """L'équipe citée dans un titre, s'il y en a une."""
        for e in sorted(self.equipes(), key=lambda e: -len(e.nom)):
            noms = [e.nom] + list(re.match(r"(.+?) \((.+)\)$", e.nom).groups() if "(" in e.nom else [])
            if any(re.search(rf"(?<!\w){re.escape(n)}(?!\w)", texte) for n in noms):
                return e.nom
        return None

    def construire_alias(self, equipe_rapport=None):
        """Noms complets, noms sans suffixe, « A. Williams », et nom ou prénom seul quand il est unique."""
        ambigus = set()

        def ajouter(alias, cle):
            if alias in self.alias and self.alias[alias] != cle:
                ambigus.add(alias)
            self.alias.setdefault(alias, cle)

        for cle, e in self.entites.items():
            if e.genre == "equipe":
                for a in [e.nom] + (list(re.match(r"(.+?) \((.+)\)$", e.nom).groups()) if "(" in e.nom else []):
                    ajouter(a, cle)
                continue
            base = [m for m in e.nom.split() if m not in SUFFIXES_NOM]
            ajouter(e.nom, cle)
            ajouter(" ".join(base), cle)
            if len(base) >= 2 and not base[0].endswith("."):
                ajouter(f"{base[0][0]}. {' '.join(base[1:])}", cle)
        for a in ambigus:
            del self.alias[a]

        # Nom ou prénom seul : seulement parmi les joueurs du contexte, et s'il est unique.
        du_contexte = [e for e in self.entites.values()
                       if e.genre == "joueur" and any(d.source == CONTEXTE for d in e.champs.values())]
        noms, prenoms = {}, {}
        for e in du_contexte:
            base = [m for m in e.nom.split() if m not in SUFFIXES_NOM]
            if len(base) >= 2:
                noms.setdefault(" ".join(base[1:]), []).append(e.nom)
                prenoms.setdefault(base[0], []).append(e.nom)
        equipe = self.alias.get(equipe_rapport)
        for partiel, porteurs, longueur in [(n, p, 4) for n, p in noms.items()] + [(n, p, 5) for n, p in prenoms.items()]:
            siens = [x for x in porteurs if self.entites[x].get("equipe") == equipe]
            if len(porteurs) > 1 and len(siens) == 1:
                porteurs = siens               # « Tucker » : Sean Tucker, le seul Tucker d'izzi
            if len(porteurs) == 1 and len(partiel) >= longueur and partiel not in self.alias and partiel not in MOTS_COURANTS:
                self.alias[partiel] = porteurs[0]
                self.partiels.add(partiel)
        self.motif = re.compile(r"(?<!\w)(?:" + "|".join(re.escape(a) for a in sorted(self.alias, key=len, reverse=True))
                                + r")(?!\w)")

    # -- recherche ---------------------------------------------------------------------------------------------

    def mentions(self, texte):
        """[(début, fin, nom de l'entité)] des joueurs et équipes cités dans le texte, de gauche à droite."""
        res = []
        for m in self.motif.finditer(texte):
            alias = m.group(0)
            if alias in self.partiels and colle_a_un_nom(texte, m.start(), m.end()):
                continue                       # « Kyler » dans « Kyler Murrey » n'est pas Kyler Murray
            res.append((m.start(), m.end(), self.alias[alias]))
        return res

    def noms_dans(self, texte, genre=None):
        vus = []
        for _, _, cle in self.mentions(texte):
            if cle not in vus and (genre is None or self.entites[cle].genre == genre):
                vus.append(cle)
        return vus


def colle_a_un_nom(texte, debut, fin):
    """Vrai si un mot à majuscule (autre qu'un mot courant) est collé avant ou après."""
    avant = re.search(r"([A-ZÀ-Ý][\w.'-]*)\s+$", texte[:debut])
    apres = re.match(r"\s+([A-ZÀ-Ý][\w.'-]*)", texte[fin:])
    return any(m and m.group(1) not in MOTS_COURANTS and not m.group(1).isupper() for m in (avant, apres))


def colonne(entete, tableau_joueurs):
    e = nettoyer(entete).lower().strip()
    if e.startswith("dispo"):
        return "dispo"
    if e.startswith("rang ") and e[5:].upper() in POSITIONS:
        return "rang_" + e[5:].upper()
    if e == "statut" and tableau_joueurs:
        return "statut_roster"                 # banc / ir / taxi, pas le statut US-08
    return COLONNES.get(e)


def lire_contexte(chemin, equipe_rapport):
    d = Donnees()
    lignes = [normaliser(l) for l in Path(chemin).read_text(encoding="utf-8").splitlines()]

    # 1. Les équipes : tableau des statuts, puis le nombre d'échanges.
    for _, _, entetes, rangees in tableaux(lignes):
        cols = [colonne(e, False) for e in entetes]
        if "equipe" in cols and ("place" in cols or "echanges" in cols) and "nom" not in cols:
            for r in rangees:
                ligne = dict(zip(cols, r))
                e = d.entite(ligne["equipe"], "equipe")
                for c, v in ligne.items():
                    if c and c != "equipe":
                        e.ajouter(c, v, CONTEXTE)

    # 2. Les joueurs : tous les tableaux avec une colonne « joueur ».
    for h2, h3, entetes, rangees in tableaux(lignes):
        cols = [colonne(e, True) for e in entetes]
        if "nom" not in cols:
            continue
        equipe_titre = d.equipe_dans(h3) or d.equipe_dans(h2)
        for r in rangees:
            ligne = dict(zip(cols, r))
            j = d.entite(ligne["nom"], "joueur")
            equipe = ligne.get("equipe") or equipe_titre
            if equipe:
                j.ajouter("equipe", d.equipe_dans(normaliser(equipe)) or equipe, CONTEXTE)
            for c, v in ligne.items():
                if c and c not in ("nom", "equipe"):
                    j.ajouter(c, v, CONTEXTE)

    # 3. Les lignes « QB du roster », les faits de la ligue et les transactions.
    h2 = h3 = ""
    for ligne in lignes:
        if ligne.startswith("## "):
            h2, h3 = ligne[3:], ""
        elif ligne.startswith("### "):
            h3 = ligne[4:]
        elif ligne.startswith("QB du roster :"):
            equipe = d.equipe_dans(h3)
            for m in re.finditer(r"([^;:]+?) \(([\d.]+) ans, valeur (\d+), ([\d.]+) pts/match 2027\)", ligne[14:]):
                j = d.entite(m.group(1), "joueur")
                j.ajouter("pos", "QB", CONTEXTE)
                j.ajouter("equipe", equipe, CONTEXTE)
                j.ajouter("age", m.group(2), CONTEXTE)
                j.ajouter("valeur", m.group(3), CONTEXTE)
                j.ajouter("ppm_2027", m.group(4), CONTEXTE)
        elif h2.startswith("Ligue"):
            for motif, nom in [(r"(\d+) équipes, ", "nombre d'équipes"), (r"Semaines jouées : (\d+)", "semaines jouées"),
                               (r"playoffs : (\d+) équipes", "équipes en playoffs"),
                               (r"à partir de la semaine (\d+)", "début des playoffs"),
                               (r"date limite \(semaine (\d+)\)", "date limite des échanges"),
                               (r"ALPHA = (\d+(?:\.\d+)?)", "ALPHA"), (r"parmi les (\d+) joueurs", "joueurs des rosters")]:
                m = re.search(motif, ligne)
                if m:
                    d.globales[nom] = Donnee(*lire_nombre(m.group(1)), CONTEXTE)
            if ligne.startswith("- Joueur de remplacement"):
                for pos, ppm in re.findall(r"\b(QB|RB|WR|TE) (\d+(?:\.\d+)?)", ligne):
                    d.globales[f"remplaçant {pos} (pts/match)"] = Donnee(*lire_nombre(ppm), CONTEXTE)
            m = re.search(r"Échanges \*\*(\w+)\*\*", ligne)
            if m:
                d.globales["échanges"] = Donnee(m.group(1), None, CONTEXTE)
        elif h2.startswith("Transactions") and ligne.startswith("- semaine"):
            d.transactions.append(nettoyer(ligne))
            for m in re.finditer(r"(?:reçoit|ajout|retrait) ([^();:]+?) \((?:QB|RB|WR|TE|K|DEF)\b", ligne):
                d.autres_noms.add(m.group(1).strip())

    # 4. Les compléments de valeur_ligue.csv (US-11).
    if VALEURS.exists():
        csv = pd.read_csv(VALEURS)
        for _, r in csv.iterrows():
            j = d.entite(r["nom"], "joueur")
            for col, champ in COLONNES_CSV.items():
                v = r[col]
                if pd.notna(v):
                    j.ajouter(champ, float(v) if isinstance(v, (int, float)) else v, CSV)
            if pd.notna(r["equipe_fantasy"]):
                j.ajouter("equipe", d.equipe_dans(normaliser(r["equipe_fantasy"])), CSV)
        for pos, ppm in csv.dropna(subset=["ppm_remplacant"]).groupby("position")["ppm_remplacant"].first().items():
            d.globales.setdefault(f"remplaçant {pos} (pts/match)", Donnee(float(ppm), None, CSV))

    # 5. Chiffres calculés : rang d'âge des titulaires, joueurs à valeur 0 et du top 20 de l'équipe du rapport.
    equipes = [e for e in d.equipes() if e.get("age_titulaires") is not None]
    ages = pd.Series({e.nom: e.get("age_titulaires") for e in equipes}).rank(method="min")
    for e in equipes:
        e.champs["rang_age"] = Donnee(float(ages[e.nom]), 0, CALCUL)
    d.construire_alias(equipe_rapport)
    cle = d.alias.get(equipe_rapport)
    if cle:
        siens = [j for j in d.entites.values() if j.genre == "joueur" and j.get("equipe") == cle
                 and any(x.source == CONTEXTE for x in j.champs.values())]
        d.entites[cle].champs["nb_valeur_0"] = Donnee(float(sum(j.get("valeur") == 0 for j in siens)), 0, CALCUL)
        d.entites[cle].champs["nb_top20"] = Donnee(
            float(sum(isinstance(j.get("rang"), float) and j.get("rang") <= 20 for j in siens)), 0, CALCUL)
    return d


# ---------------------------------------------------------------------------------------------------------------
# Le rapport découpé en unités : phrases (puces, paragraphes), cellules de tableau, titres
# ---------------------------------------------------------------------------------------------------------------

@dataclass
class Unite:
    texte: str
    section: str
    h3: str = ""
    titre: bool = False
    parent: str = ""
    entete: str = ""
    etiquette: str = ""
    rangee: list = field(default_factory=list)
    colonne: int = 0


def unites(texte):
    lignes = [nettoyer(l) for l in texte.splitlines()]
    h2 = h3 = ""
    res, pile, i = [], [], 0
    section = lambda: h2 + (f" › {h3}" if h3 else "")
    while i < len(lignes):
        ligne = lignes[i]
        if ligne.startswith("#"):
            niveau, titre = len(ligne) - len(ligne.lstrip("#")), ligne.lstrip("#").strip()
            if niveau <= 2:
                h2, h3 = titre, ""
            else:
                h3 = titre
            res.append(Unite(titre, section(), h3, titre=True))
            pile, i = [], i + 1
            continue
        if ligne.strip().startswith("|") and i + 1 < len(lignes) and est_separateur(lignes[i + 1]):
            entetes = cellules(ligne)
            i += 2
            while i < len(lignes) and lignes[i].strip().startswith("|"):
                rangee = cellules(lignes[i])
                for j, c in enumerate(rangee):
                    res.append(Unite(c, section(), h3, parent=" ".join(t for _, t in pile),
                                     entete=entetes[j] if j < len(entetes) else "",
                                     etiquette=rangee[0] if j else "", rangee=rangee, colonne=j))
                i += 1
            continue
        if not ligne.strip():
            pile, i = [], i + 1
            continue
        m = re.match(r"^(\s*)(?:[-*]|\d+\.)\s+(.*)", ligne)
        indent = len(m.group(1)) if m else len(ligne) - len(ligne.lstrip())
        corps = m.group(2) if m else ligne.strip()
        i += 1
        while i < len(lignes) and lignes[i].strip() and not re.match(r"^\s*(?:[-*]\s|\d+\.\s|[#|])", lignes[i]):
            corps += " " + lignes[i].strip()
            i += 1
        while pile and pile[-1][0] >= indent:
            pile.pop()
        parent = " ".join(t for _, t in pile)
        if m:
            pile.append((indent, corps))
        res.append(Unite(corps, section(), h3, parent=parent))
    return res


# ---------------------------------------------------------------------------------------------------------------
# Vérification des chiffres
# ---------------------------------------------------------------------------------------------------------------

NOMBRE = re.compile(r"(?<![\w§,./-])(\+)?(\d+(?:,\d+)?)(?:-(\d+(?:,\d+)?))?(\s*(?:ᵉʳ|ʳᵉ|ᵉ|er\b|re\b))?(\s*%)?(?![\d/])")


def proche(valeur, decimales, donnee):
    """Les deux arrondis se recouvrent : 260,8 et 261 oui ; 1 et 2 non."""
    tolerance = 0.5 * 10 ** -decimales + (0 if donnee.decimales is None else 0.5 * 10 ** -donnee.decimales)
    return abs(valeur - donnee.valeur) < tolerance - 1e-9


def raison_ignoree(m, avant, apres, unite):
    if unite.titre:
        return "titre"
    entier = m.group(2)
    if m.group(3) is not None:
        a, b = lire_nombre(entier)[0], lire_nombre(m.group(3))[0]
        if not (a == int(a) and b == int(b) and a + b <= 17 and not re.match(r"\s*ans", apres)):
            return "intervalle"
    if re.fullmatch(r"20[2-3]\d", entier) and not m.group(4):
        return "année"
    if re.search(r"(?:semaines?|top|cible|étape|us-|sem\.)\s*$", avant):
        return "numéro"
    if re.search(r"(?:moins de|plus de|au plus|au moins)\s*$", avant):
        return "seuil"
    if re.match(r"\s*dernières semaines", apres):
        return "numéro"
    if re.search(r"\d+ joueurs?\b.{0,25}(?:valent|vaut)\s*$", avant):
        return "décompte"
    return None


def type_nombre(m, avant, apres, indice):
    if m.group(1):
        return "difference"
    if m.group(5):
        return "pourcentage"
    if m.group(3) is not None:
        return "bilan"
    if m.group(4):
        return "place" if re.match(r"\s*place\b", apres) else "rang"
    if re.search(r"remplaçant(?: \w+)? \(?\s*$|déclin[^.]*commence à\s*$", avant) or re.match(r"\s*ans dans notre courbe", apres):
        return "concept"
    if re.match(r"\s*(?:pts?|points?)?\s*en semaine", apres):
        return "pts_semaine"
    if re.match(r"\s*(?:pts?|points?)?\s*(?:en moyenne\s+)?sur les \d+ dernières", apres):
        return "pts3"
    if re.match(r"\s*ans\b", apres):
        return "age"
    if re.match(r"\s*(?:pts|points?)\s*/\s*match", apres):
        return "ppm"
    if re.match(r"\s*matchs?\b", apres):
        return "matchs"
    if re.match(r"\s*années? pondérées?", apres):
        return "annees"
    if re.match(r"\s*points\b", apres):
        return "points"
    if re.search(r"valeur modèle\s*$", avant):
        return "valeur_modele"
    if re.search(r"valeur marché\s*$", avant):
        return "valeur_marche"
    if re.search(r"valeur(?: dynasty)?(?: de| finale)?\s*$", avant):
        return "valeur"
    if re.search(r"en échanges?\s*\(\s*$", avant):
        return "echanges"
    if re.search(r"rang(?: \w+)?(?: est)?\s*$", avant):
        return "rang"
    indice = indice.lower()
    for mot, t in [("années pondérées", "annees"), ("âge", "age"), ("pts/match", "ppm"), ("valeur modèle", "valeur_modele"),
                   ("valeur marché", "valeur_marche"), ("valeur finale", "valeur_finale"), ("rang", "rang"),
                   ("valeur", "valeur")]:
        if mot in indice:
            return t
    return "generique"


class Verificateur:
    def __init__(self, donnees, equipe_rapport):
        self.d = donnees
        self.equipe_rapport = donnees.alias.get(equipe_rapport)
        self.chiffres, self.noms, self.qualitatifs = [], [], []
        self.ignores = {}

    # -- entités candidates pour un chiffre -------------------------------------------------------------------

    def candidats(self, u, position):
        d, ordre = self.d, []
        ment = d.mentions(u.texte)
        ordre += [c for a, f, c in reversed(ment) if f <= position] + [c for a, f, c in ment if a >= position]
        if u.rangee:
            ordre += d.noms_dans(u.entete, "joueur") + d.noms_dans(u.entete)
            autres = sorted((k for k in range(len(u.rangee)) if k != u.colonne), key=lambda k: (k != 0, abs(k - u.colonne)))
            for k in autres:
                ordre += d.noms_dans(u.rangee[k])
        ordre += list(reversed(d.noms_dans(u.parent)))
        ordre += d.noms_dans(u.h3) + d.noms_dans(u.section)
        if self.equipe_rapport:
            ordre.append(self.equipe_rapport)
        return list(dict.fromkeys(ordre))

    def entites_de_section(self, u):
        textes = [u.texte, u.parent, u.h3, u.entete] + list(u.rangee)
        return list(dict.fromkeys(c for t in textes for c in self.d.noms_dans(t)))

    # -- un chiffre -------------------------------------------------------------------------------------------

    def ajouter_chiffre(self, u, extrait, rapport, donnees, statut, source):
        self.chiffres.append(dict(section=u.section, affirmation=extrait, rapport=rapport, donnees=donnees,
                                  statut=statut, source=source))

    def verifier_unite(self, u):
        masque = u.texte
        for a, f, _ in self.d.mentions(u.texte):
            masque = masque[:a] + "§" * (f - a) + masque[f:]
        sommes = self.sommes(masque)
        ancre = None
        for m in NOMBRE.finditer(masque):
            avant = masque[max(0, m.start() - 40):m.start()].lower()
            apres = masque[m.end():m.end() + 40].lower()
            raison = raison_ignoree(m, avant, apres, u)
            if raison:
                self.ignores[raison] = self.ignores.get(raison, 0) + 1
                continue
            valeur, dec = lire_nombre(m.group(2))
            texte_rapport = m.group(0).strip()
            extrait = extrait_autour(u, m.start(), m.end())
            indice = f"{u.etiquette} {u.entete}" if u.rangee else ""
            t = type_nombre(m, avant, apres, indice)
            cands = self.candidats(u, m.start())
            proches = [c for a, f, c in self.d.mentions(u.texte) if f <= m.start() and m.start() - f <= 60
                       and not re.search(r"[.:]", u.texte[f:m.start()])]
            if proches and t not in ("generique", "rang", "concept", "bilan", "place", "difference", "pourcentage"):
                cands = [proches[-1]]
            if ancre and m.start() - ancre[1] < 25:
                cands = [ancre[0]] + cands
            if m.start() in sommes:
                attendu, dec_ops, ops = sommes[m.start()]
                tol = 0.5 * 10 ** -dec + 0.5 * 10 ** -dec_ops + 1e-9
                ok = abs(valeur - attendu) <= tol
                self.ajouter_chiffre(u, extrait, texte_rapport, f"{' + '.join(ops)} = {fr(attendu, dec_ops)}",
                                     OK if ok else DIFFERENT, CALCUL)
                continue
            if t == "difference":
                self.verifier_difference(u, extrait, texte_rapport, valeur, dec, apres)
            elif t == "pourcentage":
                self.verifier_pourcentage(u, extrait, texte_rapport, valeur, dec)
            elif t == "bilan":
                self.verifier_bilan(u, extrait, texte_rapport, m, cands)
            elif t == "place":
                equipe = next((e for e in self.d.equipes() if e.get("place") == valeur), None)
                if equipe:
                    ancre = (equipe.nom, m.end())
                    self.ajouter_chiffre(u, extrait, texte_rapport, f"{fr(valeur, 0)}ᵉ place : {equipe.nom}", OK, CONTEXTE)
                else:
                    self.ajouter_chiffre(u, extrait, texte_rapport, "aucune équipe à cette place", INTROUVABLE, "")
            else:
                self.verifier_valeur(u, extrait, texte_rapport, valeur, dec, t, cands)

    def verifier_valeur(self, u, extrait, texte_rapport, valeur, dec, t, cands):
        champs, premier = CHAMPS_PAR_TYPE[t], None
        for cle in cands:
            e = self.d.entites[cle]
            presents = [(c, e.champs[c]) for c in champs if c in e.champs and isinstance(e.champs[c].valeur, float)]
            for c, donnee in presents:
                if dec and c in ENTIERS:
                    continue                   # « 0,5 » n'est pas un rang ni un nombre de matchs
                if proche(valeur, dec, donnee):
                    self.ajouter_chiffre(u, extrait, texte_rapport,
                                         f"{fr(donnee.valeur, donnee.decimales)} ({LIBELLES.get(c, c)}, {e.nom})",
                                         OK, donnee.source)
                    return
            if presents and premier is None:
                c, donnee = min(presents, key=lambda p: abs(p[1].valeur - valeur))
                premier = f"{fr(donnee.valeur, donnee.decimales)} ({LIBELLES.get(c, c)}, {e.nom})", donnee.source
        if t in ("generique", "concept", "rang"):
            for nom, donnee in self.d.globales.items():
                if isinstance(donnee.valeur, float) and proche(valeur, dec, donnee) and \
                        (t != "concept" or "remplaçant" in nom):
                    self.ajouter_chiffre(u, extrait, texte_rapport, f"{fr(donnee.valeur, donnee.decimales)} ({nom})",
                                         OK, donnee.source)
                    return
        if t in ("generique", "valeur", "valeur_modele", "valeur_marche", "valeur_finale"):
            joueurs = [c for c in self.entites_de_section(u) if self.d.entites[c].genre == "joueur"]
            for champ in [c for c in champs if c in ("valeur", "valeur_modele", "valeur_marche")]:
                for a, b in itertools.combinations(joueurs, 2):
                    va, vb = self.d.entites[a].get(champ), self.d.entites[b].get(champ)
                    if isinstance(va, float) and isinstance(vb, float) and abs(va + vb - valeur) <= 0.5 * 10 ** -dec + 0.1:
                        self.ajouter_chiffre(u, extrait, texte_rapport,
                                             f"{a} + {b} = {fr(va + vb, 1)} ({LIBELLES[champ]})", OK, CALCUL)
                        return
        if premier and t != "concept":
            self.ajouter_chiffre(u, extrait, texte_rapport, premier[0], DIFFERENT, premier[1])
        else:
            quoi = {"pts_semaine": "points d'une semaine précise", "concept": "donnée de modèle (remplaçant, courbe d'âge)",
                    "pts3": "moyenne des 3 dernières semaines"}.get(t, "donnée de ce type")
            self.ajouter_chiffre(u, extrait, texte_rapport, f"pas de {quoi} pour les noms cités", INTROUVABLE, "")

    def verifier_bilan(self, u, extrait, texte_rapport, m, cands):
        bilan = f"{lire_nombre(m.group(2))[0]:.0f}-{lire_nombre(m.group(3))[0]:.0f}"
        equipes = [c for c in cands if self.d.entites[c].get("bilan")]
        for c in equipes:
            if self.d.entites[c].get("bilan") == bilan:
                self.ajouter_chiffre(u, extrait, texte_rapport, f"{bilan} (bilan, {c})", OK, CONTEXTE)
                return
        if equipes:
            self.ajouter_chiffre(u, extrait, texte_rapport, f"{self.d.entites[equipes[0]].get('bilan')} (bilan, {equipes[0]})",
                                 DIFFERENT, CONTEXTE)
        else:
            self.ajouter_chiffre(u, extrait, texte_rapport, "aucun bilan pour les noms cités", INTROUVABLE, "")

    def sommes(self, masque):
        """Positions des résultats « a + b = c » -> (somme attendue, décimales, opérandes)."""
        res = {}
        for m in re.finditer(r"=\s*(\d+(?:,\d+)?)", masque):
            gauche = re.split(r"[|;:]", masque[:m.start()])[-1]
            ops = []
            for morceau in gauche.split("+"):
                n = next((x for x in NOMBRE.finditer(morceau) if not x.group(4) and not x.group(5)), None)
                if n:
                    ops.append(n.group(2))
            if len(ops) >= 2:
                valeurs = [lire_nombre(o) for o in ops]
                res[m.start(1)] = (sum(v for v, _ in valeurs), max(d for _, d in valeurs), ops)
        return res

    def verifier_difference(self, u, extrait, texte_rapport, valeur, dec, apres):
        champs = ["valeur_modele"] if "modèle" in apres[:25] else ["valeur_marche"] if "marché" in apres[:25] \
            else ["valeur", "valeur_modele", "valeur_marche"]
        joueurs = [c for c in self.entites_de_section(u) if self.d.entites[c].genre == "joueur"]
        groupes = [g for k in (1, 2) for g in itertools.combinations(joueurs, k)]
        meilleur = None
        for champ in champs:
            for a, b in itertools.permutations(groupes, 2):
                if set(a) & set(b):
                    continue
                va = [self.d.entites[c].get(champ) for c in a]
                vb = [self.d.entites[c].get(champ) for c in b]
                if not all(isinstance(x, float) for x in va + vb):
                    continue
                ecart = sum(va) - sum(vb)
                if abs(ecart - valeur) <= 0.5 * 10 ** -dec + 0.1:
                    self.ajouter_chiffre(u, extrait, texte_rapport,
                                         f"{' + '.join(a)} − {' + '.join(b)} = {fr(ecart, 1)} ({LIBELLES[champ]})",
                                         OK, CALCUL)
                    return
                if ecart > 0 and (meilleur is None or abs(ecart - valeur) < abs(meilleur[0] - valeur)):
                    meilleur = (ecart, a, b, champ)
        if meilleur:
            ecart, a, b, champ = meilleur
            self.ajouter_chiffre(u, extrait, texte_rapport,
                                 f"écart le plus proche : {' + '.join(a)} − {' + '.join(b)} = {fr(ecart, 1)} "
                                 f"({LIBELLES[champ]})", DIFFERENT, CALCUL)
        else:
            self.ajouter_chiffre(u, extrait, texte_rapport, "pas deux joueurs à comparer", INTROUVABLE, "")

    def verifier_pourcentage(self, u, extrait, texte_rapport, valeur, dec):
        textes = list(u.rangee) if u.rangee else [u.texte]
        nombres = [lire_nombre(n.group(2))[0] for t in textes for n in NOMBRE.finditer(nettoyer(t))
                   if not n.group(4) and not n.group(5) and n.group(3) is None]
        meilleur = None
        for a, b in itertools.combinations(nombres, 2):
            if not a or not b or a == b:
                continue
            for base in (max(a, b), min(a, b)):
                pct = abs(a - b) / base * 100
                if abs(pct - valeur) <= 0.5 * 10 ** -dec + 0.05:
                    self.ajouter_chiffre(u, extrait, texte_rapport, f"|{fr(a)} − {fr(b)}| / {fr(base)} = {fr(pct, 1)} %",
                                         OK, CALCUL)
                    return
                if meilleur is None or abs(pct - valeur) < abs(meilleur[0] - valeur):
                    meilleur = (pct, a, b, base)
        if meilleur:
            pct, a, b, base = meilleur
            self.ajouter_chiffre(u, extrait, texte_rapport,
                                 f"écart le plus proche : |{fr(a)} − {fr(b)}| / {fr(base)} = {fr(pct, 1)} %", DIFFERENT, CALCUL)
        else:
            self.ajouter_chiffre(u, extrait, texte_rapport, "pas deux valeurs à comparer", INTROUVABLE, "")

    # -- les noms ---------------------------------------------------------------------------------------------

    def verifier_noms(self, us):
        vus = {}
        for u in us:
            for a, f, cle in self.d.mentions(u.texte):
                cite = u.texte[a:f]
                if cite not in vus:
                    sources = {x.source for x in self.d.entites[cle].champs.values()}
                    source = CONTEXTE if CONTEXTE in sources or self.d.entites[cle].genre == "equipe" else CSV
                    vus[cite] = dict(nom=cite, donnees=cle, statut=OK, source=source)
            masque = u.texte
            for a, f, _ in self.d.mentions(u.texte):
                masque = masque[:a] + "§" * (f - a) + masque[f:]
            for m in re.finditer(r"[A-ZÀ-Ý][\w.'-]*(?:\s+[A-ZÀ-Ý][\w.'-]*)+", masque):
                groupe = []
                for mot in m.group(0).split() + [""]:
                    if mot and mot not in MOTS_COURANTS and not (mot.isupper() and mot not in SUFFIXES_NOM):
                        groupe.append(mot)
                        continue
                    if len(groupe) >= 2:
                        nom = " ".join(groupe)
                        if nom not in vus:
                            connu = nom in self.d.autres_noms
                            vus[nom] = dict(nom=nom, donnees="cité dans les transactions, sans statistiques" if connu
                                            else "absent du contexte et de valeur_ligue.csv",
                                            statut=OK if connu else INTROUVABLE, source=CONTEXTE if connu else "")
                    groupe = []
        self.noms = list(vus.values())

    # -- les affirmations sans chiffre ------------------------------------------------------------------------

    def qualitatif(self, u, affirmation, rapport, donnees, ok, source=CONTEXTE):
        self.qualitatifs.append(dict(section=u.section, affirmation=affirmation, rapport=rapport, donnees=donnees,
                                     statut=OK if ok else DIFFERENT, source=source))

    def equipes_visees(self, u, debut, fin):
        """Les équipes dont parle un libellé : la liste après « : », sinon l'équipe citée juste avant, sinon le contexte."""
        texte = u.texte
        suite = re.match(r"[^.:;]{0,60}?:\s*([^.;]*)", texte[fin:])
        if suite and not self.d.noms_dans(texte[fin:fin + suite.start(1)], "equipe"):
            equipes = self.d.noms_dans(suite.group(1), "equipe")
            if equipes:
                return equipes
        avant = [c for a, f, c in self.d.mentions(texte) if f <= debut and self.d.entites[c].genre == "equipe"]
        if avant:
            return [avant[-1]]
        for t in [u.parent, u.h3] + ([u.rangee[0]] if u.rangee else []):
            eq = self.d.noms_dans(t, "equipe")
            if eq:
                return [eq[-1]]
        return [self.equipe_rapport] if self.equipe_rapport else []

    def joueur_vise(self, u, debut):
        avant = [c for a, f, c in self.d.mentions(u.texte) if f <= debut and self.d.entites[c].genre == "joueur"]
        if avant:
            return avant[-1]
        for t in [u.texte] + ([u.rangee[0]] if u.rangee else []) + [u.parent, u.h3]:
            j = self.d.noms_dans(t, "joueur")
            if j:
                return j[0]
        return None

    def verifier_qualitatifs(self, u):
        texte, bas = u.texte, u.texte.lower()
        court = extrait_autour

        # Statut US-08.
        for statut in STATUTS_US08:
            for m in re.finditer(re.escape(statut), bas):
                for eq in self.equipes_visees(u, m.start(), m.end()):
                    reel = self.d.entites[eq].get("statut")
                    if reel:
                        self.qualitatif(u, court(u, m.start(), m.end()), f"{eq} : {statut}", f"statut US-08 : {reel}",
                                        reel == statut)

        # Disponibilité (blessure, bye).
        libelles = [(m.start(), m.end(), m.group(1)) for m in re.finditer(r'"(Out|Questionable|Doubtful|IR)"', texte)]
        libelles += [(m.start(), m.end(), "bye") for m in re.finditer(r"\ben bye\b", texte)]
        libelles += [(m.start(), m.end(), "") for m in re.finditer(r"(?i)\b(?:pas de|aucune) blessure signalée", texte)]
        libelles.sort()
        for k, (debut, fin, dispo) in enumerate(libelles):
            suite = re.match(r"\s*:\s*", texte[fin:])
            if suite:
                borne = libelles[k + 1][0] if k + 1 < len(libelles) else len(texte)
                zone = texte[fin:borne]
            else:
                borne = libelles[k - 1][1] if k else 0
                zone = re.split(r"[.;]", texte[borne:debut])[-1]
            joueurs = self.d.noms_dans(zone, "joueur")
            if not joueurs and u.rangee and u.colonne > 0 and not suite:
                joueurs = self.d.noms_dans(u.rangee[u.colonne - 1], "joueur")
            for j in joueurs:
                reel = self.d.entites[j].get("dispo")
                if reel is None:
                    continue
                attendu = dispo or "aucune blessure"
                self.qualitatif(u, court(u, debut, fin), f"{j} : {attendu}",
                                f"dispo : {reel or 'aucune blessure'}", reel == dispo)

        # Équipe et position : « Joueur (QB, Équipe) ».
        for a, f, cle in self.d.mentions(texte):
            e = self.d.entites[cle]
            if e.genre != "joueur":
                continue
            m = re.match(r"\s*\((QB|RB|WR|TE)\b([^)]*)\)", texte[f:])
            if not m:
                continue
            if e.get("pos"):
                self.qualitatif(u, court(u, a, f + m.end()), f"{cle} : {m.group(1)}", f"position : {e.get('pos')}",
                                e.get("pos") == m.group(1))
            equipes = self.d.noms_dans(m.group(2), "equipe")
            if equipes and e.get("equipe"):
                self.qualitatif(u, court(u, a, f + m.end()), f"{cle} : {equipes[0]}", f"équipe : {e.get('equipe')}",
                                e.get("equipe") == equipes[0])
        if u.rangee and nettoyer(u.entete).lower().startswith("pos") and u.texte in POSITIONS:
            j = self.d.noms_dans(u.rangee[0], "joueur")
            if j and self.d.entites[j[0]].get("pos"):
                reel = self.d.entites[j[0]].get("pos")
                self.qualitatif(u, f"{u.rangee[0]} / {u.entete} : {u.texte}", f"{j[0]} : {u.texte}", f"position : {reel}",
                                reel == u.texte)

        # Sous-coté ou surcoté par le marché.
        for motif, sens in [(r"marché (?:le )?sous-estime|sous-cot", "sous-coté"),
                            (r"marché (?:le )?surestime|surcot|marché le cote plus haut|cote plus haut que notre modèle",
                             "surcoté")]:
            for m in re.finditer(motif, bas):
                j = self.joueur_vise(u, m.start())
                e = self.d.entites.get(j) if j else None
                if not e or not isinstance(e.get("rang_modele"), float) or not isinstance(e.get("rang_marche"), float):
                    continue
                rm, rk = e.get("rang_modele"), e.get("rang_marche")
                ok = rm < rk if sens == "sous-coté" else rk < rm
                self.qualitatif(u, court(u, m.start(), m.end()), f"{j} : {sens} par le marché",
                                f"rang modèle {rm:.0f}, rang marché {rk:.0f}", ok)

        # Échanges ouverts ou fermés.
        etat = self.d.globales.get("échanges")
        for m in re.finditer(r"échanges (?:sont )?(fermés|ouverts)", bas):
            if etat:
                self.qualitatif(u, court(u, m.start(), m.end()), f"échanges {m.group(1)}", f"échanges {etat.valeur}",
                                etat.valeur == m.group(1))

        # Qualification pour les playoffs.
        for m in re.finditer(r"qualifiée? pour les playoffs", bas):
            eq = self.equipes_visees(u, m.start(), m.end())[0]
            g = self.d.globales
            victoires = lambda e: float(e.get("bilan").split("-")[0])
            nb, debut, jouees = (g[k].valeur for k in ("équipes en playoffs", "début des playoffs", "semaines jouées"))
            restantes = debut - 1 - jouees
            premier_exclu = next(e for e in self.d.equipes() if e.get("place") == nb + 1)
            avance = victoires(self.d.entites[eq]) - victoires(premier_exclu)
            self.qualitatif(u, court(u, m.start(), m.end()), f"{eq} : qualifié pour les playoffs",
                            f"{avance:.0f} victoires d'avance sur la {nb + 1:.0f}ᵉ place, {restantes:.0f} semaine(s) "
                            f"à jouer", avance > restantes)

        # Superlatifs sur les équipes.
        equipes = self.d.equipes()
        for motif, champ, choix, libelle in [
            (r"la plus active en échange", "echanges", "max", "le plus d'échanges"),
            (r"les plus jeunes de la ligue", "age_titulaires", "min", "titulaires les plus jeunes"),
            (r"parmi les plus âgés", "age_titulaires", "top3", "parmi les 3 âges les plus élevés"),
        ]:
            for m in re.finditer(motif, bas):
                eq = self.equipes_visees(u, m.start(), m.end())[0]
                valeurs = {e.nom: e.get(champ) for e in equipes if isinstance(e.get(champ), float)}
                v = valeurs.get(eq)
                if v is None:
                    continue
                trie = sorted(valeurs.values(), reverse=True)
                ok = {"max": v == trie[0], "min": v == trie[-1], "top3": v >= trie[2]}[choix]
                self.qualitatif(u, court(u, m.start(), m.end()), f"{eq} : {libelle}",
                                f"{LIBELLES[champ]} {fr(v)} (extrêmes de la ligue : {fr(trie[-1])} à {fr(trie[0])})", ok)

        # « le plus gros écart de l'équipe » : écart modèle/marché le plus grand chez l'équipe du rapport.
        for m in re.finditer(r"le plus gros écart de l'équipe", bas):
            j = self.joueur_vise(u, m.start())
            siens = {e.nom: abs(e.get("ecart")) for e in self.d.entites.values()
                     if e.genre == "joueur" and e.get("equipe") == self.equipe_rapport and isinstance(e.get("ecart"), float)}
            if j in siens:
                plus_gros = max(siens, key=siens.get)
                self.qualitatif(u, court(u, m.start(), m.end()), f"{j} : plus gros écart de l'équipe",
                                f"écart marché − modèle (top 100) : {j} {siens[j]:.0f} ; le plus gros : {plus_gros} {siens[plus_gros]:.0f}",
                                siens[j] == siens[plus_gros])

        # Transactions : « X a été acquis en semaine N (contre le choix AAAA RN) ».
        for m in re.finditer(r"acquis en semaine (\d+)(?: contre le choix (\d{4}) R(\d))?", texte):
            j = self.joueur_vise(u, m.start())
            if not j:
                continue
            lignes = [l for l in self.d.transactions if l.startswith(f"- semaine {m.group(1)} ") and j in l]
            ok = bool(lignes) and (not m.group(2) or f"choix {m.group(2)} R{m.group(3)}" in lignes[0])
            self.qualitatif(u, court(u, m.start(), m.end()), f"{j} : acquis en semaine {m.group(1)}"
                            + (f" contre le choix {m.group(2)} R{m.group(3)}" if m.group(2) else ""),
                            lignes[0][2:120] + "…" if lignes else "aucune transaction correspondante", ok)


def extrait_autour(u, debut, fin, largeur=70):
    texte = u.texte
    a, b = max(0, debut - largeur), min(len(texte), fin + largeur)
    while a > 0 and texte[a - 1] != " ":
        a -= 1
    while b < len(texte) and texte[b] != " ":
        b += 1
    extrait = ("…" if a > 0 else "") + texte[a:b].strip() + ("…" if b < len(texte) else "")
    if u.rangee:
        etiquette = u.etiquette or ""
        prefixe = " / ".join(x for x in (etiquette, u.entete) if x)
        return f"{prefixe} : {extrait}" if prefixe else extrait
    return extrait


# ---------------------------------------------------------------------------------------------------------------
# Programme
# ---------------------------------------------------------------------------------------------------------------

def trouver_contexte(rapport):
    texte = Path(rapport).read_text(encoding="utf-8")
    m = re.search(r"(rapports/contexte_\d{4}-\d{2}-\d{2}\.md)", texte)
    if m and (RACINE / m.group(1)).exists():
        return RACINE / m.group(1)
    m = re.search(r"(\d{4}-\d{2}-\d{2})", Path(rapport).name)
    if m:
        candidat = RACINE / "rapports" / f"contexte_{m.group(1)}.md"
        if candidat.exists():
            return candidat
    sys.exit("Fichier de contexte introuvable : précise-le avec --contexte.")


def verifier(rapport, contexte=None, equipe="izzi"):
    """Vérifie un rapport ; renvoie un dict avec les listes chiffres, noms, qualitatifs et les chiffres ignorés."""
    contexte = Path(contexte) if contexte else trouver_contexte(rapport)
    donnees = lire_contexte(contexte, equipe)
    v = Verificateur(donnees, equipe)
    us = unites(Path(rapport).read_text(encoding="utf-8"))
    for u in us:
        v.verifier_unite(u)
        v.verifier_qualitatifs(u)
    v.verifier_noms(us)
    return dict(rapport=Path(rapport), contexte=contexte, chiffres=v.chiffres, noms=v.noms,
                qualitatifs=v.qualitatifs, ignores=v.ignores)


def tableau_md(lignes, colonnes, entetes):
    echapper = lambda x: str(x).replace("|", "\\|")
    sortie = ["| " + " | ".join(entetes) + " |", "|" + "---|" * len(entetes)]
    sortie += ["| " + " | ".join(echapper(l[c]) for c in colonnes) + " |" for l in lignes]
    return "\n".join(sortie)


def compter(lignes):
    return {s: sum(l["statut"] == s for l in lignes) for s in (OK, DIFFERENT, INTROUVABLE)}


def markdown(res):
    ch, no, qu = res["chiffres"], res["noms"], res["qualitatifs"]
    for k, l in enumerate(ch, 1):
        l["n"] = k
    a_revoir = [dict(l, genre="chiffre") for l in ch if l["statut"] != OK] + \
               [dict(l, genre="nom", affirmation=l["nom"], rapport=l["nom"], section="") for l in no if l["statut"] != OK] + \
               [dict(l, genre="sans chiffre") for l in qu if l["statut"] != OK]
    seulement_csv = [l for l in ch if l["statut"] == OK and l["source"] == CSV]
    lignes = [
        f"# Vérification de {res['rapport'].name}", "",
        f"Contexte : `{res['contexte'].relative_to(RACINE) if res['contexte'].is_relative_to(RACINE) else res['contexte']}` ; "
        f"données complémentaires : `data/processed/valeur_ligue.csv`. Généré par `verifier_rapport.py` (US-14).", "",
        "## Résumé", "",
        "| | OK | différent | introuvable |", "|---|---|---|---|",
    ]
    for nom, liste in [("chiffres", ch), ("noms de joueurs et d'équipes", no), ("affirmations sans chiffre", qu)]:
        c = compter(liste)
        lignes.append(f"| {nom} | {c[OK]} | {c[DIFFERENT]} | {c[INTROUVABLE]} |")
    ign = res["ignores"]
    lignes += ["", f"Chiffres non vérifiés (dates, années, numéros de semaine ou de liste, titres, seuils, intervalles) : "
                   f"{sum(ign.values())}.",
               f"Chiffres justes mais absents du contexte (trouvés seulement dans valeur_ligue.csv) : {len(seulement_csv)}.",
               "", "## À corriger ou à vérifier", ""]
    lignes.append(tableau_md(a_revoir, ["genre", "section", "affirmation", "rapport", "donnees", "statut"],
                             ["type", "section", "affirmation", "dans le rapport", "dans les données", "statut"])
                  if a_revoir else "Rien à signaler.")
    lignes += ["", "## Chiffres", "", tableau_md(ch, ["n", "section", "affirmation", "rapport", "donnees", "statut", "source"],
                                                 ["#", "section", "affirmation", "dans le rapport", "dans les données",
                                                  "statut", "source"]),
               "", "## Noms de joueurs et d'équipes", "",
               tableau_md(no, ["nom", "donnees", "statut", "source"], ["nom cité", "dans les données", "statut", "source"]),
               "", "## Affirmations sans chiffre", "",
               tableau_md(qu, ["section", "affirmation", "rapport", "donnees", "statut"],
                          ["section", "affirmation", "dans le rapport", "dans les données", "statut"]), ""]
    return "\n".join(lignes), a_revoir


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("rapport", type=Path)
    p.add_argument("--contexte", type=Path, help="fichier de contexte (par défaut : celui cité dans le rapport)")
    p.add_argument("--sortie", type=Path, help="fichier markdown de sortie (par défaut : verification_<rapport>.md)")
    p.add_argument("--equipe", default="izzi", help="équipe du rapport (nom ou gérant)")
    args = p.parse_args()
    res = verifier(args.rapport, args.contexte, args.equipe)
    texte, a_revoir = markdown(res)
    sortie = args.sortie or args.rapport.with_name(f"verification_{args.rapport.stem}.md")
    sortie.write_text(texte, encoding="utf-8")
    for nom, liste in [("chiffres", res["chiffres"]), ("noms", res["noms"]), ("sans chiffre", res["qualitatifs"])]:
        c = compter(liste)
        print(f"{nom:>13} : {c[OK]} OK, {c[DIFFERENT]} différent(s), {c[INTROUVABLE]} introuvable(s)")
    for l in a_revoir:
        print(f"  [{l['statut']}] {l['genre']} — {l['affirmation'][:110]} | rapport : {l['rapport']} | "
              f"données : {l['donnees']}")
    print(f"Tableau complet : {sortie}")
    sys.exit(1 if a_revoir else 0)


if __name__ == "__main__":
    main()
