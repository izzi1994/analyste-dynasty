"""Application Streamlit du WAR : classement filtrable des joueurs de la ligue (WAR-05).

Utilisation :
    python war.py                   # produit data/processed/war_hebdo.csv (WAR-03, WAR-04)
    streamlit run app_war.py        # ouvre l'application dans le navigateur (http://localhost:8501)

Barre latérale : positions (choix multiple), équipe de la ligue (izzi par défaut, ou « Toute la ligue ») et
recherche par nom.
Page principale : 3 indicateurs pour izzi (WAR total, meilleur joueur, rang parmi les équipes de la ligue), puis le
classement, triable en cliquant sur l'en-tête d'une colonne.

Choix :
- Les mesures saison sont recalculées par mesures_saison() de war.py, la même fonction que le script : WAR total
  (somme des semaines jouées) et WAR par match joué.
- Les indicateurs suivent le filtre de positions (WAR d'izzi en RB, rang d'izzi en RB…), mais pas le filtre
  d'équipe ni la recherche, qui ne servent qu'au classement.
- Rang d'izzi : les équipes de la ligue classées par la somme du WAR total des joueurs de leur roster actuel ; les
  agents libres n'en font pas partie.
"""

from pathlib import Path

import pandas as pd
import streamlit as st

from rapport import MOI
from war import SORTIE as WAR_HEBDO, mesures_saison

TOUTE_LA_LIGUE = "Toute la ligue"
AGENTS_LIBRES = "agent libre"


@st.cache_data
def charger(chemin: Path, date_modif: float) -> pd.DataFrame:
    """Mesures saison par joueur. date_modif fait partie de la clé du cache : relancer war.py le vide."""
    return mesures_saison(pd.read_csv(chemin, dtype={"sleeper_id": str}))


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
    resume = charger(WAR_HEBDO, WAR_HEBDO.stat().st_mtime)
    semaines = pd.read_csv(WAR_HEBDO, usecols=["semaine"])["semaine"]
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


main()
