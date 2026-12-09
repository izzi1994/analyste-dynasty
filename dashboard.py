"""Tableau de bord d'izzi en une page HTML autonome (US-15).

Génère dashboard/index.html : un seul fichier, données et bibliothèque Plotly intégrées, qui s'ouvre dans
n'importe quel navigateur (ordinateur ou téléphone) sans serveur ni connexion Internet.

Quatre sections :
    1. Points vs âge des titulaires, avec le statut contender / reconstruction de chaque équipe (US-08) ;
    2. Pyramide d'âge par position d'izzi, comparée à une équipe moyenne de la ligue (US-07) ;
    3. Top 10 des valeurs dynasty d'izzi (US-11) ;
    4. Les 3 cibles d'échange du dernier rapport hebdomadaire (US-12).

Sources : data/clean/*.parquet et data/players_nfl.json (collecte.py, nettoyage.py),
data/processed/valeur_ligue.csv (valeur_dynasty.ipynb), rapports/rapport_AAAA-MM-JJ.md (le plus récent).

Usage :
    python dashboard.py
"""

import html
import re
from datetime import date
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go

from rapport import DOSSIER_RAPPORTS, MOI, POSITIONS, charger, statut_equipes

RACINE = Path(__file__).parent
SORTIE = RACINE / "dashboard" / "index.html"

BLEU, GRIS = "#257de0", "#b4b4b4"
ENCRE, ENCRE_2 = "#191919", "#666666"
COULEUR_POSITION = {"QB": "#257de0", "RB": "#f47230", "WR": "#00b894", "TE": "#f2a600"}
MOIS = ["janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre",
        "novembre", "décembre"]
CONFIG = {"displayModeBar": False, "responsive": True}
MISE_EN_PAGE = dict(
    font=dict(family="-apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif", size=12,
              color=ENCRE),
    paper_bgcolor="white", plot_bgcolor="white", autosize=True,
    margin=dict(t=20, l=50, r=15, b=45),
    hoverlabel=dict(bgcolor="white", font=dict(color=ENCRE)),
)
AXE = dict(gridcolor="#eeeeee", zeroline=False, linecolor="#cccccc", tickfont=dict(color=ENCRE_2))


def fr(x, decimales=1):
    return f"{x:.{decimales}f}".replace(".", ",")


def date_fr(jour):
    return f"{jour.day} {MOIS[jour.month - 1]} {jour.year}"


# ---------------------------------------------------------------------------------------------------------------
# 1. Points vs âge des titulaires (US-08)
# ---------------------------------------------------------------------------------------------------------------

def placer_etiquettes(e):
    """Position du nom de chaque équipe : au-dessus, sinon en dessous, à droite ou à gauche, pour éviter les
    chevauchements sur un écran étroit (boîtes approximatives en unités du graphique)."""
    largeur_x = (e["age_titulaires"].max() - e["age_titulaires"].min()) / 7     # ~ largeur d'un nom
    hauteur_y = (e["points"].max() - e["points"].min()) / 14                   # ~ hauteur d'une ligne
    decalages = {"top center": (0, 1), "bottom center": (0, -1), "middle right": (1, 0), "middle left": (-1, 0)}
    places, positions = [], {}
    for i, r in e.sort_values("points", ascending=False).iterrows():
        for pos, (dx, dy) in decalages.items():
            cx, cy = r["age_titulaires"] + dx * largeur_x * 0.6, r["points"] + dy * hauteur_y
            libre = all(abs(cx - x) > largeur_x and abs(cy - y) > hauteur_y * 0.9 or
                        abs(cy - y) > hauteur_y * 0.9 or abs(cx - x) > largeur_x for x, y in places)
            points_libres = all(abs(cx - a) > largeur_x * 0.5 or abs(cy - b) > hauteur_y * 0.6
                                for a, b in zip(e["age_titulaires"], e["points"]) if (a, b) != (r["age_titulaires"], r["points"]))
            if libre and points_libres:
                break
        positions[i] = pos
        places.append((cx, cy))
    return positions


def graphique_statuts(e):
    moi = e["display_name"] == MOI
    med_points, med_age = e["points"].median(), e["age_titulaires"].median()
    positions = placer_etiquettes(e)
    fig = go.Figure()
    for est_moi in (False, True):
        d = e[moi == est_moi]
        fig.add_trace(go.Scatter(
            x=d["age_titulaires"], y=d["points"], mode="markers+text",
            marker=dict(size=15 if est_moi else 10, color=BLEU if est_moi else GRIS, line=dict(width=2, color="white")),
            text=[f"<b>{n}</b>" if est_moi else n for n in d["team_name"]],
            textposition=[positions[i] for i in d.index],
            textfont=dict(size=11 if est_moi else 9, color=ENCRE if est_moi else ENCRE_2),
            customdata=d[["equipe", "bilan", "statut", "place"]],
            hovertemplate="<b>%{customdata[0]}</b><br>bilan %{customdata[1]} (%{customdata[3]}ᵉ)<br>"
                          "%{y:.1f} points · titulaires de %{x:.1f} ans<br>%{customdata[2]}<extra></extra>",
            showlegend=False, cliponaxis=False))
    pointille = dict(color=ENCRE_2, width=1, dash="dot")
    fig.add_hline(y=med_points, line=pointille)
    fig.add_vline(x=med_age, line=pointille)
    x0, x1 = e["age_titulaires"].min() - 0.6, e["age_titulaires"].max() + 0.6
    y0, y1 = e["points"].min() - 170, e["points"].max() + 170
    for x, y, ax, ay, texte in [(x0, y1, "left", "top", "CONTENDER<br>DURABLE"),
                                (x1, y1, "right", "top", "CONTENDER<br>FENÊTRE COURTE"),
                                (x0, y0, "left", "bottom", "RECONSTRUCTION<br>ENGAGÉE"),
                                (x1, y0, "right", "bottom", "RECONSTRUCTION<br>À LANCER")]:
        fig.add_annotation(x=x, y=y, text=texte, showarrow=False, xanchor=ax, yanchor=ay, align=ax,
                           font=dict(size=9, color="#999999"))
    fig.update_layout(**MISE_EN_PAGE, height=460,
                      xaxis=dict(AXE, title="âge moyen des titulaires (ans)", range=[x0, x1]),
                      yaxis=dict(AXE, title="points marqués cette saison", range=[y0, y1]))
    ligne = e[moi].iloc[0]
    rang_points = int(e["points"].rank(ascending=False, method="min")[moi].iloc[0])
    rang_age = int(e["age_titulaires"].rank(method="min")[moi].iloc[0])
    phrase = (f"Chaque point est une équipe : en haut, celles qui marquent plus que la médiane ({fr(med_points)} points) ; "
              f"à gauche, celles dont les titulaires sont plus jeunes que la médiane ({fr(med_age)} ans). "
              f"<strong>izzi est « {ligne['statut']} »</strong> : {fr(ligne['points'])} points ({rang_points}ᵉ) "
              f"avec des titulaires de {fr(ligne['age_titulaires'])} ans ({rang_age}ᵉ plus jeune).")
    return fig, phrase


# ---------------------------------------------------------------------------------------------------------------
# 2. Pyramide d'âge d'izzi vs la ligue (US-07)
# ---------------------------------------------------------------------------------------------------------------

def graphique_pyramide(d, e):
    roster = d["roster_joueurs"]
    df = roster[roster["position"].isin(POSITIONS)].copy()
    naissance = pd.to_datetime(df["player_id"].map(lambda pid: d["base"].get(pid, {}).get("birth_date")))
    df["age"] = (pd.Timestamp.today().normalize() - naissance).dt.days / 365.25
    df = df.dropna(subset=["age"])
    df["age_entier"] = df["age"].astype(int).clip(upper=36)        # 36 = « 36 ans et plus »
    mon_roster = e.loc[e["display_name"] == MOI, "roster_id"].iloc[0]
    nb_equipes = df["roster_id"].nunique()
    ages = list(range(df["age_entier"].min(), df["age_entier"].max() + 1))

    fig = go.Figure()
    for pos in POSITIONS:
        p = df[df["position"] == pos]
        miens = p[p["roster_id"] == mon_roster]
        nb = miens.groupby("age_entier").size().reindex(ages, fill_value=0)
        noms = miens.groupby("age_entier")["nom"].apply(", ".join).reindex(ages, fill_value="")
        ligue = p.groupby("age_entier").size().reindex(ages, fill_value=0) / nb_equipes
        style = dict(color=COULEUR_POSITION[pos], line=dict(color="white", width=1))
        fig.add_trace(go.Bar(y=ages, x=-nb, orientation="h", name=pos, legendgroup=pos, marker=style,
                             customdata=list(zip(nb, noms)),
                             hovertemplate=f"izzi · {pos} · %{{y}} ans : %{{customdata[0]}}<br>"
                                           f"%{{customdata[1]}}<extra></extra>"))
        fig.add_trace(go.Bar(y=ages, x=ligue, orientation="h", name=pos, legendgroup=pos, showlegend=False,
                             marker=dict(style, opacity=0.45),
                             hovertemplate=f"ligue (équipe moyenne) · {pos} · %{{y}} ans : %{{x:.1f}}<extra></extra>"))
    maxi = max(df[df["roster_id"] == mon_roster].groupby("age_entier").size().max(),
               df.groupby("age_entier").size().max() / nb_equipes)
    graduations = list(range(-int(maxi) - 1, int(maxi) + 2))
    fig.add_vline(x=0, line=dict(color=ENCRE_2, width=1))
    for x, texte, ancre in [(-maxi - 0.8, "<b>izzi</b>", "left"), (maxi + 0.8, "équipe moyenne", "right")]:
        fig.add_annotation(x=x, y=ages[-1] + 1.2, text=texte, showarrow=False, xanchor=ancre,
                           font=dict(size=11, color=ENCRE))
    fig.update_layout(**MISE_EN_PAGE, height=480, barmode="relative", bargap=0.12,
                      legend=dict(orientation="h", yanchor="bottom", y=1.06, x=0, title=None),
                      xaxis=dict(AXE, title="nombre de joueurs", range=[-maxi - 1, maxi + 1], tickvals=graduations,
                                 ticktext=[str(abs(v)) for v in graduations]),
                      yaxis=dict(AXE, title="âge", dtick=2, range=[ages[0] - 0.6, ages[-1] + 1.8],
                                 tickvals=list(range(ages[0] + ages[0] % 2, 37, 2)),
                                 ticktext=[str(a) if a < 36 else "36+" for a in range(ages[0] + ages[0] % 2, 37, 2)]))
    fig.update_layout(margin=dict(MISE_EN_PAGE["margin"], t=45))

    miens = df[df["roster_id"] == mon_roster]
    moy_moi = miens.groupby("position")["age"].mean()
    moy_ligue = df.groupby("position")["age"].mean()
    ecarts = (moy_moi - moy_ligue).reindex(POSITIONS)
    plus_jeune = ecarts.idxmin()
    morceaux = ", ".join(f"{p} {fr(moy_moi[p])} ans (ligue {fr(moy_ligue[p])})" for p in POSITIONS)
    phrase = (f"À gauche, les joueurs d'izzi par âge ; à droite, une équipe moyenne de la ligue (couleurs pâles). "
              f"Âge moyen par position : {morceaux}. "
              f"<strong>C'est en {plus_jeune} qu'izzi est le plus jeune par rapport à la ligue "
              f"({fr(ecarts[plus_jeune])} an{'s' if abs(ecarts[plus_jeune]) >= 2 else ''}).</strong>")
    return fig, phrase


# ---------------------------------------------------------------------------------------------------------------
# 3. Top 10 des valeurs d'izzi (US-11)
# ---------------------------------------------------------------------------------------------------------------

def graphique_top10(d, e):
    mon_roster = e.loc[e["display_name"] == MOI, "roster_id"].iloc[0]
    v = d["valeurs"]
    top = v[v["roster_id"] == mon_roster].nsmallest(10, "rang").iloc[::-1]
    fig = go.Figure(go.Bar(
        x=top["valeur"], y=top["nom"], orientation="h", showlegend=False,
        marker=dict(color=[COULEUR_POSITION.get(p, GRIS) for p in top["position"]], cornerradius=4),
        text=[f"{x:.0f} · {r:.0f}ᵉ" for x, r in zip(top["valeur"], top["rang"])], textposition="outside",
        textfont=dict(color=ENCRE, size=11), cliponaxis=False,
        customdata=top[["position", "age", "rang", "rang_modele", "rang_marche", "ppm_projete_2027"]],
        hovertemplate="<b>%{y}</b> (%{customdata[0]}, %{customdata[1]:.1f} ans)<br>valeur %{x:.1f}, "
                      "%{customdata[2]}ᵉ de la ligue<br>notre modèle %{customdata[3]}ᵉ · marché %{customdata[4]}ᵉ<br>"
                      "%{customdata[5]:.1f} pts/match projetés en 2027<extra></extra>"))
    for pos in POSITIONS:                    # légende des couleurs de position
        fig.add_trace(go.Bar(x=[None], y=[None], marker_color=COULEUR_POSITION[pos], name=pos, showlegend=True))
    fig.update_layout(**MISE_EN_PAGE, height=440, bargap=0.3, showlegend=True,
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0),
                      xaxis=dict(AXE, title="valeur dynasty", range=[0, top["valeur"].max() * 1.25]),
                      yaxis=dict(AXE, showgrid=False, automargin=True))
    fig.update_layout(margin=dict(MISE_EN_PAGE["margin"], t=35, l=10))
    dans_top20 = int((v.loc[v["roster_id"] == mon_roster, "rang"] <= 20).sum())
    meilleur = top.iloc[-1]
    ecart = top.assign(e=top["rang_marche"] - top["rang_modele"]).sort_values("e").iloc[-1]
    phrase = (f"Valeur dynasty = moitié notre modèle (production projetée au-dessus d'un remplaçant, sur les années "
              f"productives qui restent), moitié le consensus du marché ; le chiffre après la valeur est le rang dans "
              f"la ligue. <strong>izzi a {dans_top20} joueurs dans le top 20</strong>, emmené par {meilleur['nom']} "
              f"({meilleur['rang']:.0f}ᵉ). Le plus sous-coté par le marché : {ecart['nom']} "
              f"({ecart['rang_modele']:.0f}ᵉ pour notre modèle, {ecart['rang_marche']:.0f}ᵉ pour le marché).")
    return fig, phrase


# ---------------------------------------------------------------------------------------------------------------
# 4. Les 3 cibles d'échange du dernier rapport (US-12)
# ---------------------------------------------------------------------------------------------------------------

def dernier_rapport():
    rapports = sorted(DOSSIER_RAPPORTS.glob("rapport_????-??-??.md"))
    if not rapports:
        raise SystemExit("Aucun rapport dans rapports/ : lance d'abord rapport.py et rédige le rapport.")
    return rapports[-1]


def en_ligne(texte):
    """Markdown en ligne -> HTML : gras, italique, code."""
    texte = html.escape(texte, quote=False)
    texte = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", texte)
    texte = re.sub(r"(?<!\*)\*(?!\s)(.+?)\*", r"<em>\1</em>", texte)
    return re.sub(r"`(.+?)`", r"<code>\1</code>", texte)


def bloc_html(lignes):
    """Markdown d'une cible (tableau, puces sur deux niveaux, paragraphes) -> HTML."""
    sortie, i = [], 0
    while i < len(lignes):
        ligne = lignes[i]
        if ligne.strip().startswith("|"):
            rangees = []
            while i < len(lignes) and lignes[i].strip().startswith("|"):
                if not re.match(r"^\|[\s:|-]+\|$", lignes[i].strip()):
                    rangees.append([c.strip() for c in lignes[i].strip().strip("|").split("|")])
                i += 1
            entete, corps = rangees[0], rangees[1:]
            sortie.append('<div class="defile"><table><thead><tr>' +
                          "".join(f"<th>{en_ligne(c)}</th>" for c in entete) + "</tr></thead><tbody>" +
                          "".join("<tr>" + "".join(f"<td>{en_ligne(c)}</td>" for c in r) + "</tr>" for r in corps) +
                          "</tbody></table></div>")
            continue
        if re.match(r"^\s*- ", ligne):
            items = []                       # (niveau, texte)
            while i < len(lignes) and (re.match(r"^\s*- ", lignes[i]) or
                                       (lignes[i].startswith("  ") and lignes[i].strip() and items)):
                m = re.match(r"^(\s*)- (.*)", lignes[i])
                if m:
                    items.append([1 if len(m.group(1)) >= 2 else 0, m.group(2)])
                else:
                    items[-1][1] += " " + lignes[i].strip()
                i += 1
            html_items, ouvert = ["<ul>"], False
            for niveau, texte in items:
                if niveau and not ouvert:
                    html_items[-1] = html_items[-1].removesuffix("</li>") + "<ul>"
                    ouvert = True
                elif not niveau and ouvert:
                    html_items.append("</ul></li>")
                    ouvert = False
                html_items.append(f"<li>{en_ligne(texte)}</li>")
            html_items.append("</ul></li></ul>" if ouvert else "</ul>")
            sortie.append("".join(html_items))
            continue
        if ligne.strip():
            sortie.append(f"<p>{en_ligne(ligne.strip())}</p>")
        i += 1
    return "\n".join(sortie)


def cibles(chemin):
    """Les sous-sections « ### n. … » de la section « 3 cibles d'échange » du rapport."""
    texte = chemin.read_text(encoding="utf-8")
    m = re.search(r"^## [^\n]*cibles[^\n]*\n(.*?)(?=^## )", texte, flags=re.M | re.S)
    if not m:
        raise SystemExit(f"Section « cibles d'échange » introuvable dans {chemin.name}.")
    section = m.group(1)
    intro = section.split("### ")[0].strip()
    blocs = re.findall(r"^### (.+?)\n(.*?)(?=^### |\Z)", section, flags=re.M | re.S)
    titre_section = re.search(r"^## ([^\n]*cibles[^\n]*)", texte, flags=re.M).group(1)
    return titre_section, intro, [(titre, corps.strip().splitlines()) for titre, corps in blocs]


# ---------------------------------------------------------------------------------------------------------------
# La page
# ---------------------------------------------------------------------------------------------------------------

CSS = """
* { box-sizing: border-box; }
body { margin: 0; background: #f6f7f9; color: #191919; line-height: 1.5;
       font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; }
main { max-width: 860px; margin: 0 auto; padding: 16px 12px 40px; }
header h1 { font-size: 1.5rem; margin: 8px 0 4px; }
header p { margin: 0; color: #666; font-size: .9rem; }
nav { display: flex; flex-wrap: wrap; gap: 6px; margin: 14px 0 4px; }
nav a { font-size: .8rem; color: #1757ac; text-decoration: none; background: #e6f0fc; padding: 4px 10px;
        border-radius: 999px; }
section { background: white; border: 1px solid #e4e6ea; border-radius: 10px; padding: 16px 14px; margin-top: 16px; }
section h2 { font-size: 1.1rem; margin: 0 0 2px; }
.us { color: #888; font-size: .75rem; font-weight: normal; }
.explication { font-size: .9rem; color: #333; margin: 8px 0 0; }
.graphique { width: 100%; }
.cible { border-top: 1px solid #eee; padding-top: 12px; margin-top: 12px; }
.cible h3 { font-size: 1rem; margin: 0 0 8px; color: #1757ac; }
.defile { overflow-x: auto; }
table { border-collapse: collapse; font-size: .82rem; width: 100%; }
th, td { text-align: left; padding: 5px 6px; border-bottom: 1px solid #eee; vertical-align: top; }
th { background: #f6f7f9; font-weight: 600; }
td:first-child { color: #666; white-space: nowrap; }
ul { padding-left: 20px; margin: 8px 0; font-size: .88rem; }
.cible p { font-size: .88rem; }
footer { color: #888; font-size: .75rem; margin-top: 20px; text-align: center; }
@media (max-width: 520px) { header h1 { font-size: 1.25rem; } section { padding: 12px 10px; } }
"""


def section_graphique(ancre, titre, us, fig, phrase, inclure_plotly):
    graphique = fig.to_html(full_html=False, include_plotlyjs="inline" if inclure_plotly else False,
                            config=CONFIG, default_width="100%", div_id=f"graphique-{ancre}")
    return (f'<section id="{ancre}"><h2>{titre} <span class="us">{us}</span></h2>'
            f'<div class="graphique">{graphique}</div><p class="explication">{phrase}</p></section>')


def main():
    d = charger()
    e = statut_equipes(d)
    semaines = int(d["points_semaines"]["semaine"].max())
    rapport = dernier_rapport()
    date_rapport = date.fromisoformat(re.search(r"\d{4}-\d{2}-\d{2}", rapport.name).group(0))
    titre_cibles, intro, blocs = cibles(rapport)

    sections = [
        section_graphique("statuts", "Qui gagne, qui vieillit ?", "US-08", *graphique_statuts(e), inclure_plotly=True),
        section_graphique("pyramide", "Pyramide d'âge d'izzi", "US-07", *graphique_pyramide(d, e), inclure_plotly=False),
        section_graphique("top10", "Top 10 des valeurs d'izzi", "US-11", *graphique_top10(d, e), inclure_plotly=False),
    ]
    cartes = "".join(f'<div class="cible"><h3>{en_ligne(titre)}</h3>{bloc_html(corps)}</div>' for titre, corps in blocs)
    sections.append(
        f'<section id="cibles"><h2>{en_ligne(titre_cibles)} <span class="us">US-12</span></h2>'
        f'<p class="explication">Tirées du rapport hebdomadaire du {date_fr(date_rapport)}. {en_ligne(intro)}</p>'
        f'{cartes}</section>')

    moi = e[e["display_name"] == MOI].iloc[0]
    page = f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Tableau de bord — {html.escape(moi['team_name'])} ({MOI})</title>
<style>{CSS}</style>
</head>
<body>
<main>
<header>
<h1>Tableau de bord — {html.escape(moi['team_name'])} ({MOI})</h1>
<p>Mis à jour le {date_fr(date.today())} · données Sleeper après la semaine {semaines} ·
{moi['bilan']}, {moi['place']}ᵉ de la ligue</p>
<nav><a href="#statuts">Statut des équipes</a><a href="#pyramide">Pyramide d'âge</a>
<a href="#top10">Top 10</a><a href="#cibles">Cibles d'échange</a></nav>
</header>
{"".join(sections)}
<footer>Généré par dashboard.py (US-15). Survolez ou touchez un graphique pour voir le détail.</footer>
</main>
</body>
</html>
"""
    SORTIE.parent.mkdir(exist_ok=True)
    SORTIE.write_text(page, encoding="utf-8")
    print(f"Tableau de bord enregistré : {SORTIE} ({SORTIE.stat().st_size / 1e6:.1f} Mo, rapport du {date_rapport:%d/%m/%Y})")


if __name__ == "__main__":
    main()
