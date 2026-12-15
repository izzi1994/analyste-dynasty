"""Distribution des scores d'équipe semaine par semaine : moyenne et écart-type de la ligue (WAR-01).

Utilisation :
    python war_distributions.py
    → data/processed/distributions_semaines.csv  (semaine, moyenne, ecart_type, nb_equipes)
    → graphiques/18_distributions_semaines.png   (moyenne ± 1 écart-type, score d'izzi en surimpression)

Ces deux chiffres serviront au WAR (victoires au-dessus du remplaçant) : la probabilité qu'un score batte un
adversaire pris au hasard dépend de l'écart au score moyen, rapporté à l'écart-type de la semaine.

Choix :
- points_semaines.csv a une ligne par joueur ; le score d'équipe (points_equipe, déjà la somme des titulaires)
  est répété sur chaque ligne : on garde une ligne par (semaine, équipe).
- Semaine jouée = toutes les équipes ont un score > 0 (exclut une semaine collectée avant ses matchs).
- Écart-type de population (ddof=0) : les 12 équipes sont toute la ligue, pas un échantillon d'une ligue plus
  grande. L'écart-type d'échantillon (ddof=1) serait 4 % plus grand (√(12/11)).
"""

from pathlib import Path

import pandas as pd
import plotly.graph_objects as go

from contexte import Chemin, courant
from rapport import MOI

ENTREE = Chemin("raw/points_semaines.csv")
SORTIE = Chemin("processed/distributions_semaines.csv")
GRAPHIQUE = Path("graphiques/18_distributions_semaines.png")


def roster_id_moi(pseudo: str | None = None) -> int:
    """roster_id de l'équipe d'un gérant de la ligue courante. Sans pseudo : l'utilisateur courant (contexte.py),
    retrouvé par son user_id s'il est connu (application : propriétaire ou co-gérant du roster), sinon par son nom
    affiché (izzi pour les scripts). Avec un pseudo : le gérant de ce nom affiché. LookupError s'il n'a pas d'équipe
    dans la ligue."""
    gerants = pd.read_csv(Chemin("raw/gerants.csv"), dtype={"user_id": str})
    rosters = pd.read_csv(Chemin("raw/rosters.csv"), dtype={"owner_id": str, "co_owners": str})
    ctx = courant()
    if pseudo is None and ctx.user_id:
        user_id = ctx.user_id
    else:
        pseudo = pseudo or ctx.pseudo
        trouves = gerants.loc[gerants.display_name.str.lower() == pseudo.lower(), "user_id"]
        if trouves.empty:
            raise LookupError(f"{pseudo} n'est pas gérant de cette ligue")
        user_id = trouves.iloc[0]
    co = rosters["co_owners"].fillna("").str.split(";") if "co_owners" in rosters else pd.Series([[]] * len(rosters))
    a_lui = (rosters.owner_id == user_id) | co.map(lambda c: user_id in c)
    if not a_lui.any():
        raise LookupError(f"{pseudo or ctx.pseudo} n'a pas d'équipe dans cette ligue")
    return int(rosters.loc[a_lui, "roster_id"].iloc[0])


def scores_equipes(chemin: Path = ENTREE) -> pd.DataFrame:
    """Une ligne par (semaine, roster_id) avec le score de l'équipe, semaines jouées seulement."""
    brut = pd.read_csv(chemin)
    scores = brut.drop_duplicates(["semaine", "roster_id"])[["semaine", "roster_id", "points_equipe"]]
    jouee = scores.groupby("semaine")["points_equipe"].transform(lambda s: (s > 0).all())
    return scores[jouee].reset_index(drop=True)


def distributions(scores: pd.DataFrame) -> pd.DataFrame:
    return (scores.groupby("semaine")["points_equipe"]
            .agg(moyenne="mean", ecart_type=lambda s: s.std(ddof=0), nb_equipes="count")
            .reset_index()
            .round({"moyenne": 2, "ecart_type": 2}))


def graphique(dist: pd.DataFrame, scores: pd.DataFrame) -> go.Figure:
    haut, bas = dist.moyenne + dist.ecart_type, dist.moyenne - dist.ecart_type
    izzi = scores[scores.roster_id == roster_id_moi()].sort_values("semaine")
    fig = go.Figure([
        go.Scatter(x=dist.semaine, y=haut, mode="lines", line=dict(width=0), showlegend=False, hoverinfo="skip"),
        go.Scatter(x=dist.semaine, y=bas, mode="lines", line=dict(width=0), fill="tonexty",
                   fillcolor="rgba(99,110,250,0.2)", name="± 1 écart-type", hoverinfo="skip"),
        go.Scatter(x=dist.semaine, y=dist.moyenne, mode="lines+markers", line=dict(color="#636EFA", width=3),
                   name="Moyenne de la ligue", customdata=dist[["ecart_type"]],
                   hovertemplate="Semaine %{x}<br>Moyenne %{y:.1f}<br>Écart-type %{customdata[0]:.1f}<extra></extra>"),
        go.Scatter(x=izzi.semaine, y=izzi.points_equipe, mode="markers", marker=dict(color="#EF553B", size=9),
                   name="Twin Towers (izzi)", hovertemplate="Semaine %{x}<br>izzi %{y:.1f}<extra></extra>"),
    ])
    fig.update_layout(title="Scores d'équipe par semaine : moyenne de la ligue ± 1 écart-type",
                      xaxis=dict(title="Semaine", dtick=1), yaxis_title="Points de l'équipe",
                      template="plotly_white", legend=dict(orientation="h", y=-0.2))
    return fig


def main(avec_graphique: bool = True) -> None:
    """avec_graphique=False : sans l'export PNG (Kaleido a besoin de Chrome), pour donnees_saison.py (DEP-02)."""
    scores = scores_equipes()
    dist = distributions(scores)
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    dist.to_csv(SORTIE, index=False)
    print(dist.to_string(index=False))
    print(f"\n→ {SORTIE}")
    if avec_graphique:
        graphique(dist, scores).write_image(GRAPHIQUE, width=1100, scale=2)
        print(f"→ {GRAPHIQUE}")


if __name__ == "__main__":
    main()
