"""Apparence de l'application Streamlit (app_war.py) : couleurs des graphiques, bandeau « terrain » et style CSS.

Les couleurs de base (fond, texte, boutons, barre latérale) et la police des titres sont dans .streamlit/config.toml.

- Bandeau : un terrain de football vu d'en haut, dont les lignes sont les semaines de la saison NFL (1 à 18) au lieu
  des verges. Le ballon est posé sur la semaine de la page : il avance vers la zone des buts au fil de la saison.
- Indicateurs (st.metric) : panneau de pointage, chiffres ambrés sur fond sapin.
- Couleurs des graphiques : tons d'automne, choisis par calcul pour rester distincts en thème clair et sombre, y
  compris pour un daltonien. Les 4 positions se distinguent toutes deux à deux ; les 8 joueurs du graphique semaine
  par semaine sont plus proches, donc chacun a aussi son symbole.
"""

from html import escape
from urllib.parse import quote

import streamlit as st

CITROUILLE, GRIS_AUTRES = "#d2601a", "#9c998d"  # joueurs de l'utilisateur, autres joueurs
COULEUR_POSITION = {"QB": "#c25a8a", "RB": "#2c7a4b", "WR": "#3f8fc9", "TE": "#b8860b"}
COULEURS = ["#c8500f", "#1f8a70", "#7a5fb0", "#3f8fc9", "#6f8f1f", "#c25a8a", "#2c7a4b", "#b8860b"]
SYMBOLES = ["circle", "square", "diamond", "triangle-up", "x", "star", "triangle-down", "pentagon"]
ROUGE_CHUTE, VERT_PLAT = "#c0394b", "#2f8f5f"
# Surlignage des alertes : bandes larges et transparentes, sous la courbe du joueur.
BANDES = {"zone morte": "rgba(120, 118, 108, 0.30)", "chute": "rgba(240, 175, 30, 0.45)"}
COULEUR_CHANGEMENT = {"sort": "#f7d8cf", "entre": "#d9ebd0", "change de case": "#d8e6f1"}
JAUNE_DIFFERENCE = "#fbe6ac"

SEMAINES_NFL = 18  # saison régulière

# Image de fond CSS : st.html retire les balises <svg> du HTML.
BALLON = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 24">
<path d="M1 12C8 1 32 1 39 12C32 23 8 23 1 12Z" fill="#8a4420" stroke="#f3efe2" stroke-width="1.2"/>
<path d="M13 12H27M16 9.2V14.8M20 9.2V14.8M24 9.2V14.8" stroke="#f3efe2" stroke-width="1.7" stroke-linecap="round"/>
</svg>"""

CSS = """<style>
.terrain {
  background: #24503a; color: #f6f2e6; border-radius: 0.6rem; overflow: hidden; margin-bottom: 0.5rem;
}
.terrain-texte { padding: 1.4rem 1.6rem 1.1rem; }
.terrain .terrain-texte h1 {
  font-family: Graduate, serif; font-weight: 400; font-size: 1.9rem; color: #f6f2e6; padding: 0; margin: 0; line-height: 1.2; text-wrap: balance;
}
.terrain-texte p { color: #d5dfd2; margin: 0.5rem 0 0; max-width: 90ch; font-size: 0.95rem; }
.terrain-jeu { display: flex; height: 3.6rem; border-top: 2px solid rgba(246, 242, 230, 0.75); }
.terrain-but { flex: 0 0 1.6rem; background: #c8500f; }
.terrain-lignes { flex: 1; display: grid; grid-template-columns: repeat(18, 1fr); }
.terrain-semaine {
  position: relative; display: flex; align-items: flex-end; justify-content: center; padding-bottom: 0.2rem;
  border-left: 1px solid rgba(246, 242, 230, 0.4); font-size: 0.8rem; color: #d5dfd2;
  font-variant-numeric: tabular-nums;
}
.terrain-semaine:nth-child(odd) { background: #2b5c43; }
.terrain-semaine:last-child { border-right: 1px solid rgba(246, 242, 230, 0.4); }
.terrain-semaine.ici { color: #f4b942; font-weight: 700; }
.terrain-semaine.ici::before {
  content: ""; position: absolute; top: 0.4rem; left: 50%; width: 2.3rem; height: 1.4rem; z-index: 1;
  transform: translateX(-50%) rotate(-12deg); background: url("data:image/svg+xml,__BALLON__") center / contain no-repeat;
}
/* Sous-titres : les petites marques de la ligne de côté. */
[data-testid="stMain"] [data-testid="stHeading"] h3 {
  margin: 1.4rem 0 0.8rem; padding-bottom: 1rem;
  background: repeating-linear-gradient(90deg, #d2601a 0 2px, transparent 2px 22px) left bottom / 100% 7px no-repeat;
}
/* Indicateurs : panneau de pointage. */
[data-testid="stMetric"] {
  background: #1b2c23; border-radius: 0.5rem; padding: 0.9rem 1.1rem; border-bottom: 4px solid #c8500f;
  min-height: 6.8rem;
}
[data-testid="stMetricLabel"], [data-testid="stMetricLabel"] * { color: #d5dfd2; }
[data-testid="stMetric"] [data-testid="stTooltipIcon"] svg { stroke: #d5dfd2 !important; }
[data-testid="stSidebar"] [data-testid="stSliderThumbValue"] { color: #f4b942; }
[data-testid="stMetricValue"], [data-testid="stMetricValue"] * { color: #f4b942; }
[class*="st-key-pointage_"] [data-testid="stMetric"] { min-height: 8.4rem; }
@media (max-width: 640px) {
  [class*="st-key-pointage_"] [data-testid="stMetric"] { min-height: 0; }
  .terrain-texte { padding: 1.1rem 1.1rem 0.9rem; }
  .terrain .terrain-texte h1 { font-size: 1.5rem; }
  .terrain-but { flex-basis: 0.7rem; }
  .terrain-semaine { font-size: 0.65rem; }
  .terrain-semaine:nth-child(even):not(.ici) span { visibility: hidden; }
  .terrain-semaine.ici::before { width: 1.8rem; }
}
</style>""".replace("__BALLON__", quote(BALLON))


def appliquer_style() -> None:
    """Feuille de style de l'application, à appeler une fois par exécution, après st.set_page_config."""
    st.html(CSS)


def bandeau(titre: str, sous_titre: str = "", semaine: int | None = None) -> None:
    """Titre de la page sur un terrain dont les lignes sont les semaines NFL ; ballon sur `semaine`, si fournie.

    titre et sous_titre sont du texte simple : ils sont échappés, car ils peuvent contenir un pseudo Sleeper.
    """
    ici = min(max(int(semaine), 1), SEMAINES_NFL) if semaine is not None else None
    cases = "".join(
        f'<div class="terrain-semaine{" ici" if s == ici else ""}"><span>{s}</span></div>'
        for s in range(1, SEMAINES_NFL + 1))
    description = f"Semaine {ici} sur {SEMAINES_NFL} de la saison NFL" if ici else "Les semaines de la saison NFL"
    # Un mot composé (« au-dessus ») ne se coupe pas en fin de ligne.
    titre_html = " ".join(f'<span style="white-space: nowrap">{escape(m)}</span>' if "-" in m else escape(m)
                          for m in titre.split())
    texte = f"<p>{escape(sous_titre)}</p>" if sous_titre else ""
    st.html(f'<div class="terrain"><div class="terrain-texte"><h1>{titre_html}</h1>{texte}</div>'
            f'<div class="terrain-jeu" role="img" aria-label="{description}" title="{description}">'
            f'<div class="terrain-but"></div><div class="terrain-lignes">{cases}</div>'
            '<div class="terrain-but"></div></div></div>')
