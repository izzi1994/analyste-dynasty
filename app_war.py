"""Application Streamlit du WAR : classement filtrable et évolution semaine par semaine (WAR-05, WAR-06).

Utilisation :
    python war.py                   # produit data/processed/war_hebdo.csv (WAR-03, WAR-04)
    streamlit run app_war.py        # ouvre l'application dans le navigateur (http://localhost:8501)

Barre latérale : positions (choix multiple), équipe de la ligue (izzi par défaut, ou « Toute la ligue ») et
recherche par nom.
Page principale : 3 indicateurs pour izzi (WAR total, meilleur joueur, rang parmi les équipes de la ligue), puis le
classement, triable en cliquant sur l'en-tête d'une colonne, et enfin le graphique du WAR hebdomadaire et cumulé
des joueurs choisis (les 3 premiers du classement par défaut).

Choix :
- Les mesures saison sont recalculées par mesures_saison() de war.py, la même fonction que le script : WAR total
  (somme des semaines jouées) et WAR par match joué.
- Les indicateurs suivent le filtre de positions (WAR d'izzi en RB, rang d'izzi en RB…), mais pas le filtre
  d'équipe ni la recherche, qui ne servent qu'au classement.
- Rang d'izzi : les équipes de la ligue classées par la somme du WAR total des joueurs de leur roster actuel ; les
  agents libres n'en font pas partie.
- Graphique : une semaine bye ou absent n'a pas de WAR ; la courbe est interrompue (trou), sans relier les semaines
  voisines. Le WAR cumulé garde sa valeur pendant l'absence mais n'est pas tracé ces semaines-là : la courbe reprend
  au niveau où elle s'était arrêtée. La survol donne le statut et les points de chaque semaine. La ligne 0 est le
  niveau du remplaçant. Les joueurs sont identifiés par leur nom (unique dans war_hebdo.csv ; une partie des
  joueurs n'a pas d'identifiant Sleeper).
"""

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from rapport import MOI
from war import SORTIE as WAR_HEBDO, mesures_saison

TOUTE_LA_LIGUE = "Toute la ligue"
AGENTS_LIBRES = "agent libre"
# Palette catégorielle distincte et lisible en clair comme en sombre (8 joueurs au plus à la fois).
COULEURS = ["#2a6fdb", "#e8743b", "#19a979", "#d64550", "#8e6bd6", "#b8860b", "#13a4b4", "#c45ab3"]
MAX_JOUEURS = len(COULEURS)


@st.cache_data
def charger(chemin: Path, date_modif: float) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Lignes joueur-semaine et mesures saison par joueur. date_modif fait partie de la clé du cache : relancer
    war.py le vide."""
    hebdo = pd.read_csv(chemin, dtype={"sleeper_id": str})
    hebdo["war_cumule"] = hebdo.sort_values("semaine").groupby("nom")["war"].cumsum()
    hebdo.loc[hebdo["statut"] != "joué", "war_cumule"] = None  # trou dans la courbe, pas de point
    return hebdo, mesures_saison(hebdo)


def graphique_war(hebdo: pd.DataFrame, joueurs: list[str]) -> go.Figure:
    """WAR hebdomadaire (en haut) et cumulé (en bas) des joueurs choisis ; trous en bye et en absence."""
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.08,
                        subplot_titles=("WAR de la semaine", "WAR cumulé"))
    semaines = sorted(hebdo["semaine"].unique())
    for i, nom in enumerate(joueurs):
        d = hebdo[hebdo["nom"] == nom].set_index("semaine").reindex(semaines)
        couleur = COULEURS[i % len(COULEURS)]
        survol = [f"{st_}" + (f" · {pts:.1f} pts" if pd.notna(pts) else "")
                  for st_, pts in zip(d["statut"].fillna("—"), d["points"])]
        for ligne, colonne in ((1, "war"), (2, "war_cumule")):
            fig.add_trace(go.Scatter(
                x=semaines, y=d[colonne], name=nom, legendgroup=nom, showlegend=ligne == 1,
                mode="lines+markers", connectgaps=False, line={"color": couleur, "width": 2},
                marker={"size": 6}, customdata=survol,
                hovertemplate=f"<b>{nom}</b><br>semaine %{{x}} · %{{customdata}}<br>WAR %{{y:.3f}}<extra></extra>",
            ), row=ligne, col=1)
    for ligne in (1, 2):
        fig.add_hline(y=0, line={"color": "#888", "width": 1, "dash": "dot"}, row=ligne, col=1)
    fig.update_xaxes(dtick=1, title_text="Semaine", row=2, col=1)
    fig.update_yaxes(title_text="victoires", zeroline=False)
    fig.update_layout(height=620, hovermode="closest", margin={"t": 40, "b": 40},
                      legend={"orientation": "h", "y": 1.08, "x": 0})
    return fig


def indicateurs(resume: pd.DataFrame, equipe_moi: str) -> None:
    equipes = (resume[resume["equipe_fantasy"] != AGENTS_LIBRES]
               .groupby("equipe_fantasy")["war_total"].sum().sort_values(ascending=False))
    rang = equipes.index.get_loc(equipe_moi) + 1 if equipe_moi in equipes.index else None
    a_moi = resume[resume["equipe_fantasy"] == equipe_moi]
    meilleur = a_moi.loc[a_moi["war_total"].idxmax()] if len(a_moi) else None

    c1, c2, c3 = st.columns(3)
    c1.metric(f"WAR total d'{MOI}", f"{a_moi['war_total'].sum():.2f}",
              help="Somme du WAR total des joueurs du roster actuel, positions filtrées.")
    c2.metric(f"Meilleur joueur d'{MOI}", meilleur["nom"] if meilleur is not None else "—",
              f"{meilleur['war_total']:.2f} WAR" if meilleur is not None else None, delta_color="off")
    c3.metric(f"Rang d'{MOI} dans la ligue", f"{rang} / {len(equipes)}" if rang else "—",
              help="Équipes classées par la somme du WAR total de leur roster actuel, positions filtrées.")


def main():
    st.set_page_config(page_title="WAR de la ligue", layout="wide")
    st.title("WAR : victoires au-dessus du remplaçant")

    if not WAR_HEBDO.exists():
        st.error(f"{WAR_HEBDO} est introuvable : lance d'abord `python war.py`.")
        st.stop()
    hebdo, resume = charger(WAR_HEBDO, WAR_HEBDO.stat().st_mtime)
    semaines = hebdo["semaine"]
    st.caption(f"Semaines {semaines.min()} à {semaines.max()} · {len(resume)} joueurs · "
               "équipe fantasy = roster actuel")

    # Barre latérale : chaque widget renvoie sa valeur courante à chaque exécution du script.
    equipes = sorted(e for e in resume["equipe_fantasy"].unique() if e != AGENTS_LIBRES)
    equipe_moi = next(e for e in equipes if e.endswith(f"({MOI})"))
    with st.sidebar:
        st.header("Filtres")
        positions_dispo = ["QB", "RB", "WR", "TE"]
        positions = st.multiselect("Positions", positions_dispo, default=positions_dispo)
        options = [TOUTE_LA_LIGUE] + equipes + [AGENTS_LIBRES]
        equipe = st.selectbox("Équipe", options, index=options.index(equipe_moi))
        recherche = st.text_input("Rechercher un joueur", placeholder="ex. Lamb")

    par_position = resume[resume["position"].isin(positions)]
    indicateurs(par_position, equipe_moi)

    classement = par_position
    if equipe != TOUTE_LA_LIGUE:
        classement = classement[classement["equipe_fantasy"] == equipe]
    if recherche.strip():
        classement = classement[classement["nom"].str.contains(recherche.strip(), case=False, regex=False)]
    classement = classement.sort_values("war_total", ascending=False).reset_index(drop=True)
    classement.insert(0, "rang", classement.index + 1)

    st.subheader(f"Classement · {equipe} · {len(classement)} joueurs")
    st.dataframe(
        classement[["rang", "nom", "position", "equipe_fantasy", "war_total", "war_par_match", "matchs"]],
        hide_index=True, width="stretch", height=600,
        column_config={
            "rang": st.column_config.NumberColumn("Rang", help="Rang au WAR total, dans la sélection"),
            "nom": "Joueur",
            "position": "Position",
            "equipe_fantasy": "Équipe",
            "war_total": st.column_config.NumberColumn("WAR total", format="%.2f",
                                                       help="Contribution réelle, absences comprises"),
            "war_par_match": st.column_config.NumberColumn("WAR par match joué", format="%.3f",
                                                           help="Niveau quand il est sur le terrain"),
            "matchs": st.column_config.NumberColumn("Matchs joués"),
        },
    )

    st.subheader("WAR semaine par semaine")
    tous = resume.sort_values("war_total", ascending=False)["nom"].tolist()
    joueurs = st.multiselect(
        f"Joueurs (jusqu'à {MAX_JOUEURS})", tous, default=classement["nom"].head(3).tolist(),
        max_selections=MAX_JOUEURS, help="Par défaut, les 3 premiers du classement filtré.")
    if joueurs:
        st.plotly_chart(graphique_war(hebdo, joueurs), width="stretch")
        st.caption("Trou dans la courbe = semaine de bye ou absence (pas de WAR). "
                   "Ligne pointillée = niveau du remplaçant.")
    else:
        st.info("Choisis au moins un joueur.")


main()
