"""Application Streamlit du WAR : classement, WAR par position, évolution semaine par semaine et alertes
(WAR-05 à WAR-07, WAR-10 à WAR-12), et page « Alignement optimal » (OPT-05, victoire max OPT-06, projections
Sleeper OPT-08).

Utilisation :
    streamlit run app_war.py        # ouvre l'application dans le navigateur (http://localhost:8501)

Données (DEP-02) : au démarrage, l'application recharge la saison en cours depuis les API Sleeper et nflverse et
recalcule le WAR et les projections (donnees_saison.preparer, environ 15 secondes), puis garde le résultat une
heure (st.cache_data(ttl=3600)). Les saisons passées viennent de data/historique.parquet, versionné dans le dépôt :
l'application tourne donc dans le cloud sans aucun fichier local. Si les API sont injoignables, elle se rabat sur
les fichiers de data/ déjà présents, s'il y en a.

Mise à jour à la demande (DEP-04) : le bouton « Mettre à jour les données » de la barre latérale vide le cache de la
saison (et celui de l'optimiseur) et relance l'application, au plus une fois toutes les DELAI_MAJ (5 minutes) depuis
la dernière mise à jour, automatique ou non. Pendant le chargement, un indicateur tourne avec le temps écoulé.
Toutes les heures affichées sont en heure de l'Est (America/Toronto, heure normale ou avancée selon la date) : le
serveur, lui, est en UTC dans le cloud.

Multi-utilisateur : une page d'accueil demande le nom d'utilisateur Sleeper, retrouve son user_id puis ses ligues NFL
de la saison en cours (comptes.py), et l'utilisateur choisit sa ligue dans un menu. L'application suit alors cette
ligue et l'équipe de l'utilisateur dans cette ligue, sur les deux pages : indicateurs, joueurs surlignés, joueurs
superposés, alignement optimal et adversaire. Le choix est gardé dans st.session_state et dans l'adresse
(?user=nom&league=identifiant) : un lien partagé rouvre directement la bonne ligue. L'ancien lien ?equipe=pseudo
ouvre la ligue d'izzi pour ce gérant. Les données et l'optimiseur sont mis en cache par ligue (league_id) ; les
fichiers d'une autre ligue que celle d'izzi vont dans data/ligues/<league_id>/ (contexte.py), vidé à chaque
démarrage du serveur (contexte.nettoyer_ligues). Erreurs prévues, avec
un message clair : nom introuvable, aucune ligue NFL cette saison, utilisateur absent de la ligue, ligue non
supportée (joueurs défensifs individuels, saison pas commencée). Plus bas dans les textes, « izzi » désigne
l'utilisateur connecté.

Barre latérale : positions (choix multiple), équipe du classement (mon équipe par défaut, une autre, « Toute la
ligue » ou les agents libres) et recherche par nom.
Page principale : 3 indicateurs pour izzi (WAR total, meilleur joueur, rang parmi les équipes de la ligue), puis le
classement, triable en cliquant sur l'en-tête d'une colonne, le WAR total de tous les joueurs de la ligue à une
position, en barres du plus grand au plus petit (joueurs d'izzi en bleu ; WAR total ou WAR par match joué), le
WAR hebdomadaire de chaque position (médiane et bande 25e-75e percentile, joueurs d'izzi superposés, en un seul
graphique ou un petit graphique par position), et enfin le graphique du WAR hebdomadaire et cumulé
des joueurs choisis (les 3 premiers du classement par défaut), avec les alertes surlignées, et le tableau des
alertes des joueurs du classement.

Alertes (WAR-07), calculées sur les semaines jouées seulement, en moyenne mobile (MM) du WAR sur FENETRE matchs :
- zone morte : la MM reste sous le seuil (0 = niveau du remplaçant) pendant au moins DUREE_MIN matchs d'affilée ;
- chute : la MM tombe sous la moyenne des matchs joués avant la fenêtre (la référence, au moins REF_MIN matchs)
  d'au moins SEUIL_CHUTE victoire par match, alors que cette référence était au-dessus du seuil de zone morte
  (un joueur déjà sous le remplaçant ne « chute » pas). La référence n'utilise que le passé : c'est ce qu'on aurait
  vu en temps réel.
Les seuils se règlent dans la barre latérale. Une alerte couvre les semaines de la première fenêtre à la dernière
semaine signalée ; elle est « en cours » si elle va jusqu'au dernier match joué du joueur.

Choix :
- Les mesures saison sont recalculées par mesures_saison() de war.py, la même fonction que le script : WAR total
  (somme des semaines jouées) et WAR par match joué.
- Les indicateurs suivent le filtre de positions (WAR d'izzi en RB, rang d'izzi en RB…), mais pas le filtre
  d'équipe ni la recherche, qui ne servent qu'au classement.
- Rang d'izzi : les équipes de la ligue classées par la somme du WAR total des joueurs de leur roster actuel ; les
  agents libres n'en font pas partie.
- Tiers (WAR-12), sur le graphique en barres : les joueurs affichés, triés, sont coupés en tiers à chaque chute,
  c'est-à-dire chaque écart d'au moins SEUIL_TIER (victoires, ou victoires par match) entre deux joueurs voisins.
  Seuil absolu plutôt que relatif à l'écart médian : avec tous les joueurs affichés, l'écart médian devient minuscule
  et chaque petite marche du haut du classement ouvrait un tier d'un joueur. Un tier d'au moins 2 joueurs est dit
  plat si tous ses joueurs tiennent dans la hauteur d'une chute (WAR haut − WAR bas ≤ seuil) : ils se valent. Un
  long tier sans chute mais d'étendue plus grande est « en pente » : le WAR y glisse peu à peu.
- WAR hebdomadaire par position (WAR-11) : la médiane et la bande du 25e au 75e percentile sont calculées chaque
  semaine sur les joueurs des rosters de la ligue qui ont joué (agents libres exclus : avec eux, la médiane des TE
  tomberait sous le remplaçant, à −0,06, et ne décrirait plus un joueur utile). Les positions sont celles du filtre
  de la barre latérale.
- Page « Alignement optimal » (OPT-05) : l'alignement actuel d'izzi dans Sleeper et celui de l'optimiseur
  (optimiseur.calculer, OPT-03 et OPT-04), case par case, avec les points projetés. Les changements sont surlignés :
  rouge = sort de l'alignement, vert = entre, bleu = reste titulaire mais change de case. Un titulaire actuel
  exclu (bye, blessé) compte 0 point, comme dans optimiseur.py. Le calcul (API Sleeper, calendrier nflverse) est
  gardé 5 minutes en cache ; le bouton « Actualiser » le relance.
- Section « Points max ou victoire max » (OPT-06) : côte à côte, l'alignement qui maximise les points projetés et
  celui qui maximise la probabilité de battre l'adversaire de la semaine (parmi les 20 meilleurs par points), avec
  la probabilité de victoire de chacun et l'explication de leur différence (optimiseur.explication_victoire). Les
  joueurs qui ne sont que dans l'un des deux sont surlignés en jaune.
- Graphique : une semaine bye ou absent n'a pas de WAR ; la courbe est interrompue (trou), sans relier les semaines
  voisines. Le WAR cumulé garde sa valeur pendant l'absence mais n'est pas tracé ces semaines-là : la courbe reprend
  au niveau où elle s'était arrêtée. La survol donne le statut et les points de chaque semaine. La ligne 0 est le
  niveau du remplaçant. Les joueurs sont identifiés par leur nom (unique dans war_hebdo.csv ; une partie des
  joueurs n'a pas d'identifiant Sleeper).
"""

from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

import comptes
from contexte import LIGUE_DEFAUT, Chemin, activer, courant, nettoyer_ligues
from donnees_saison import preparer
from optimiseur import A_SURVEILLER, N_ALIGNEMENTS, calculer, explication_victoire, nom_equipe, texte_plan
from war_distributions import roster_id_moi
from war import MIN_MATCHS_ECART, SORTIE as WAR_HEBDO, mesures_saison

TOUTE_LA_LIGUE = "Toute la ligue"
PARAM_USER, PARAM_LIGUE = "user", "league"  # adresse : ?user=nom Sleeper&league=league_id
PARAM_EQUIPE = "equipe"  # ancien lien (?equipe=pseudo) : ce gérant, dans la ligue d'izzi
AGENTS_LIBRES = "agent libre"
# Palette catégorielle distincte et lisible en clair comme en sombre (8 joueurs au plus à la fois).
COULEURS = ["#2a6fdb", "#e8743b", "#19a979", "#d64550", "#8e6bd6", "#b8860b", "#13a4b4", "#c45ab3"]
MAX_JOUEURS = len(COULEURS)
BLEU_MOI, GRIS_AUTRES = "#257de0", "#b4b4b4"  # mêmes couleurs que les graphiques des notebooks
COULEUR_POSITION = {"QB": "#257de0", "RB": "#f47230", "WR": "#00b894", "TE": "#f2a600"}  # comme les notebooks
NOMS_MAX = 40  # au-delà, les noms sous les barres deviennent illisibles
SEUIL_TIER = {"war_total": 0.10, "war_par_match": 0.010}  # chute minimale entre deux joueurs voisins
MESURES = {"war_total": "WAR total (victoires)", "war_par_match": "WAR par match joué (victoires par match)"}
# Surlignage des alertes : bandes larges et transparentes, couleurs hors de la palette des joueurs.
BANDES = {"zone morte": "rgba(110, 110, 110, 0.30)", "chute": "rgba(240, 175, 30, 0.45)"}
# Réglages par défaut des alertes, ajustables dans la barre latérale.
FENETRE, DUREE_MIN, SEUIL_ZONE, SEUIL_CHUTE = 3, 3, 0.0, 0.10
REF_MIN = 4  # matchs joués avant la fenêtre pour qu'une référence de chute compte


@st.cache_data
def charger(chemin: Path, date_modif: float) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Lignes joueur-semaine et mesures saison par joueur. date_modif fait partie de la clé du cache : relancer
    war.py le vide."""
    hebdo = pd.read_csv(chemin, dtype={"sleeper_id": str})
    hebdo["war_cumule"] = hebdo.sort_values("semaine").groupby("nom")["war"].cumsum()
    hebdo.loc[hebdo["statut"] != "joué", "war_cumule"] = None  # trou dans la courbe, pas de point
    return hebdo, mesures_saison(hebdo)


def suites(masque: pd.Series) -> list[tuple[int, int]]:
    """Positions (début, fin) de chaque suite de True consécutifs."""
    resultat, debut = [], None
    for i, vrai in enumerate(list(masque) + [False]):
        if vrai and debut is None:
            debut = i
        elif not vrai and debut is not None:
            resultat.append((debut, i - 1))
            debut = None
    return resultat


@st.cache_data
def detecter_alertes(hebdo: pd.DataFrame, fenetre: int, duree_min: int, seuil_zone: float,
                     seuil_chute: float) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Alertes (une ligne par zone morte ou chute) et moyenne mobile de chaque semaine jouée."""
    joues = hebdo[hebdo["statut"] == "joué"].sort_values(["nom", "semaine"])
    alertes, moyennes = [], []
    for nom, g in joues.groupby("nom", sort=False):
        g = g.reset_index(drop=True)
        mm = g["war"].rolling(fenetre, min_periods=fenetre).mean()
        reference = g["war"].expanding().mean().shift(fenetre)  # moyenne des matchs avant la fenêtre
        matchs_avant = pd.Series(range(len(g))) - fenetre + 1
        moyennes.append(pd.DataFrame({"nom": nom, "semaine": g["semaine"], "mm": mm}))
        candidats = [("zone morte", s) for s in suites(mm < seuil_zone) if s[1] - s[0] + 1 >= duree_min]
        chute = (reference - mm >= seuil_chute) & (matchs_avant >= REF_MIN) & (reference > seuil_zone)
        candidats += [("chute", s) for s in suites(chute)]
        for type_, (a, b) in candidats:
            alertes.append({
                "nom": nom, "equipe_fantasy": g.at[0, "equipe_fantasy"], "type": type_,
                "debut": int(g.at[a - fenetre + 1, "semaine"]), "fin": int(g.at[b, "semaine"]),
                "duree": b - a + 1, "mm_min": mm[a:b + 1].min(),
                "reference": reference[a:b + 1].max() if type_ == "chute" else None,
                "baisse": (reference - mm)[a:b + 1].max() if type_ == "chute" else None,
                "en_cours": b == len(g) - 1,
            })
    colonnes = ["nom", "equipe_fantasy", "type", "debut", "fin", "duree", "mm_min", "reference", "baisse",
                "en_cours"]
    alertes = pd.DataFrame(alertes, columns=colonnes)
    return alertes, pd.concat(moyennes, ignore_index=True)


def joueurs_position(resume: pd.DataFrame, position: str, mesure: str) -> pd.DataFrame:
    """Joueurs de la ligue à une position, triés par la mesure (war_total ou war_par_match), du plus grand au plus
    petit. En WAR par match, seuls les joueurs avec au moins MIN_MATCHS_ECART matchs joués comptent : sur 1 ou 2
    matchs, la valeur par match est trop instable (même seuil que les écarts de war.py)."""
    d = resume[resume["position"] == position]
    if mesure == "war_par_match":
        d = d[d["matchs"] >= MIN_MATCHS_ECART]
    return d.sort_values(mesure, ascending=False).reset_index(drop=True)


def tiers(valeurs: pd.Series, seuil: float) -> pd.DataFrame:
    """Coupe des valeurs triées en ordre décroissant en tiers, à chaque chute d'au moins `seuil` entre voisins.

    Rend, pour chaque valeur (même index) : tier (1, 2…), chute vers le joueur suivant si elle ouvre un nouveau
    tier (sinon NaN).
    """
    ecarts = valeurs.diff(-1)  # écart avec le joueur suivant (positif : liste décroissante)
    coupe = ecarts >= seuil - 1e-12
    tier = coupe.shift(1, fill_value=False).cumsum() + 1
    return pd.DataFrame({"tier": tier, "chute": ecarts.where(coupe)}, index=valeurs.index)


def resume_tiers(d: pd.DataFrame, mesure: str, seuil: float, equipe_moi: str) -> pd.DataFrame:
    """Une ligne par tier : taille, bornes, étendue, baisse moyenne par rang, plat ou en pente, chute vers le tier
    suivant et joueurs d'izzi."""
    lignes = []
    for t, g in d.groupby("tier", sort=True):
        n = len(g)
        haut, bas = g[mesure].iloc[0], g[mesure].iloc[-1]
        pas = (haut - bas) / (n - 1) if n > 1 else float("nan")
        lignes.append({
            "tier": t, "joueurs": n,
            "de": g["nom"].iloc[0], "a": g["nom"].iloc[-1],
            "haut": haut, "bas": bas, "pas": pas,
            "zone": "—" if n == 1 else ("plate" if haut - bas <= seuil + 1e-12 else "en pente"),
            "chute": g["chute"].iloc[-1],
            "moi": ", ".join(g.loc[g["equipe_fantasy"] == equipe_moi, "nom"]),
        })
    return pd.DataFrame(lignes)


def graphique_position(resume: pd.DataFrame, position: str, nombre: int, equipe_moi: str,
                       mesure: str = "war_total", seuil_tier: float | None = None) -> go.Figure:
    """WAR (total ou par match joué) des `nombre` meilleurs joueurs de la ligue à une position, en barres
    décroissantes.

    Tous les joueurs de la position, quelle que soit leur équipe fantasy (agents libres compris) ; ceux d'izzi en
    bleu. Les noms ne sont écrits sous les barres que s'ils restent lisibles (NOMS_MAX barres au plus) ; sinon, le
    survol donne le nom de chaque barre.
    """
    d = joueurs_position(resume, position, mesure).head(nombre).copy()
    d["rang"] = d.index + 1
    if seuil_tier is not None:
        d = d.join(tiers(d[mesure], seuil_tier))
    chez_moi = d["equipe_fantasy"] == equipe_moi
    fig = go.Figure(go.Bar(
        x=d["nom"], y=d[mesure],
        marker={"color": [BLEU_MOI if m else GRIS_AUTRES for m in chez_moi]},
        customdata=d[["rang", "equipe_fantasy", "matchs", "war_total", "war_par_match"]
                     + (["tier"] if seuil_tier is not None else [])],
        hovertemplate="<b>%{x}</b> · %{customdata[0]}ᵉ" + (" · tier %{customdata[5]}" if seuil_tier is not None
                                                           else "")
                      + "<br>%{customdata[1]}<br>WAR %{customdata[3]:.2f} en "
                      "%{customdata[2]} matchs (%{customdata[4]:.3f} par match)<extra></extra>",
    ))
    fig.add_hline(y=0, line={"color": "#888", "width": 1, "dash": "dot"})
    if seuil_tier is not None:
        ajouter_tiers(fig, d, mesure, seuil_tier)
    noms_lisibles = len(d) <= NOMS_MAX
    fig.update_xaxes(categoryorder="array", categoryarray=d["nom"], showticklabels=noms_lisibles,
                     tickangle=-45, title_text=None if noms_lisibles else
                     f"{len(d)} joueurs, du plus grand WAR au plus petit (survoler une barre pour son nom)")
    fig.update_yaxes(title_text=MESURES[mesure], zeroline=False)
    # Noms inclinés sous les barres : il leur faut une marge basse plus grande.
    fig.update_layout(height=520 if noms_lisibles else 460, bargap=0.15, showlegend=False,
                      margin={"t": 20, "b": 150 if noms_lisibles else 40})
    return fig


def ajouter_tiers(fig: go.Figure, d: pd.DataFrame, mesure: str, seuil: float) -> None:
    """Tiers en fond (gris clair un sur deux, vert pour un tier plat), étiquette « T1 »… en haut de chaque tier
    d'au moins 2 joueurs, et chaque chute en trait rouge entre deux barres, sa hauteur écrite à mi-marche."""
    infos = resume_tiers(d, mesure, seuil, equipe_moi="").set_index("tier")
    positions = d.reset_index(drop=True)
    for t, g in positions.groupby("tier"):
        x0, x1 = g.index.min() - 0.5, g.index.max() + 0.5
        plate = infos.loc[t, "zone"] == "plate"
        fond = "rgba(0, 184, 148, 0.13)" if plate else ("rgba(0, 0, 0, 0.045)" if t % 2 else "rgba(0, 0, 0, 0)")
        fig.add_vrect(x0=x0, x1=x1, fillcolor=fond, line_width=0, layer="below")
        if len(g) >= 2:
            fig.add_annotation(x=(x0 + x1) / 2, y=1, yref="paper", yanchor="bottom", showarrow=False,
                               text=f"T{t}" + (" · plat" if plate else ""),
                               font={"size": 11, "color": "#00866b" if plate else "#666"})
    for i, chute in positions["chute"].dropna().items():
        fig.add_vline(x=i + 0.5, line={"color": "#d64550", "width": 1.5, "dash": "dash"})
        # Hauteur de la chute écrite à mi-marche, juste à droite du trait, au-dessus de la barre plus basse.
        milieu = positions[mesure].iloc[i] - chute / 2
        fig.add_annotation(x=i + 0.5, y=milieu, showarrow=False, xanchor="left", yanchor="middle", xshift=2,
                           bgcolor="rgba(255, 255, 255, 0.85)",
                           text=f"−{chute:.2f}" if mesure == "war_total" else f"−{chute:.3f}",
                           font={"size": 10, "color": "#d64550"})


def rgba(couleur: str, opacite: float) -> str:
    """#rrggbb → rgba(r, g, b, opacite), pour les bandes transparentes."""
    r, g, b = (int(couleur[i:i + 2], 16) for i in (1, 3, 5))
    return f"rgba({r}, {g}, {b}, {opacite})"


def quartiles_position(hebdo: pd.DataFrame) -> pd.DataFrame:
    """25e percentile, médiane et 75e percentile du WAR de chaque (position, semaine), sur les joueurs des rosters
    qui ont joué."""
    joues = hebdo[(hebdo["statut"] == "joué") & (hebdo["equipe_fantasy"] != AGENTS_LIBRES)]
    q = joues.groupby(["position", "semaine"])["war"].quantile([0.25, 0.5, 0.75]).unstack()
    q.columns = ["p25", "mediane", "p75"]
    return q.join(joues.groupby(["position", "semaine"]).size().rename("joueurs")).reset_index()


def graphique_bandes(hebdo: pd.DataFrame, positions: list[str], joueurs_moi: list[str],
                     petits_multiples: bool) -> go.Figure:
    """WAR hebdomadaire par position : médiane (tirets) et bande 25e-75e percentile des joueurs des rosters, joueurs
    d'izzi superposés en lignes pleines (trous en bye et en absence).

    Un seul graphique : bandes et joueurs aux couleurs de leur position. Petits multiples : un graphique par
    position (2 colonnes, mêmes axes), bande grise et joueurs d'izzi chacun dans sa couleur, pour les distinguer.
    """
    quartiles = quartiles_position(hebdo)
    semaines = sorted(hebdo["semaine"].unique())
    if petits_multiples:
        lignes = (len(positions) + 1) // 2
        fig = make_subplots(rows=lignes, cols=2, shared_xaxes=True, shared_yaxes=True, vertical_spacing=0.12,
                            horizontal_spacing=0.05, subplot_titles=[f"<b>{p}</b>" for p in positions])
        case = {p: (i // 2 + 1, i % 2 + 1) for i, p in enumerate(positions)}
    else:
        fig = go.Figure()
        case = {p: (None, None) for p in positions}
    joueurs = hebdo[hebdo["nom"].isin(joueurs_moi)]
    for position in positions:
        ligne, colonne = case[position]
        q = quartiles[quartiles["position"] == position].set_index("semaine").reindex(semaines)
        teinte = "#9a9a9a" if petits_multiples else COULEUR_POSITION[position]
        groupe = f"bande {position}"
        fig.add_trace(go.Scatter(x=semaines, y=q["p75"], mode="lines", line={"width": 0}, legendgroup=groupe,
                                 showlegend=False, hoverinfo="skip"), row=ligne, col=colonne)
        fig.add_trace(go.Scatter(
            x=semaines, y=q["p25"], mode="lines", line={"width": 0}, fill="tonexty",
            fillcolor=rgba(teinte, 0.22), legendgroup=groupe, hoverinfo="skip",
            name=f"{position} : 25e-75e percentile" if not petits_multiples else "25e-75e percentile",
            showlegend=not petits_multiples or position == positions[0]), row=ligne, col=colonne)
        fig.add_trace(go.Scatter(
            x=semaines, y=q["mediane"], mode="lines", line={"color": teinte, "width": 2, "dash": "dash"},
            legendgroup=groupe, name=f"{position} : médiane" if not petits_multiples else "médiane",
            showlegend=not petits_multiples or position == positions[0],
            customdata=q[["p25", "p75", "joueurs"]],
            hovertemplate=f"<b>{position}</b> · semaine %{{x}}<br>médiane %{{y:.3f}}<br>"
                          "25e-75e : %{customdata[0]:.3f} à %{customdata[1]:.3f}<br>"
                          "%{customdata[2]} joueurs des rosters<extra></extra>"), row=ligne, col=colonne)
        a_tracer = joueurs[joueurs["position"] == position].groupby("nom")["war"].sum().sort_values(ascending=False)
        for i, nom in enumerate(a_tracer.index):
            d = joueurs[joueurs["nom"] == nom].set_index("semaine").reindex(semaines)
            couleur = COULEURS[i % len(COULEURS)] if petits_multiples else COULEUR_POSITION[position]
            fig.add_trace(go.Scatter(
                x=semaines, y=d["war"], mode="lines+markers", connectgaps=False, name=nom,
                line={"color": couleur, "width": 2}, marker={"size": 5}, showlegend=False,
                customdata=d["statut"].fillna("—"),
                hovertemplate=f"<b>{nom}</b> ({position})<br>semaine %{{x}} · %{{customdata}}"
                              "<br>WAR %{y:.3f}<extra></extra>"), row=ligne, col=colonne)
            # Nom écrit au bout de la ligne (dernière semaine jouée), à la place d'une légende.
            derniere = d["war"].last_valid_index()
            if derniere is not None:
                fig.add_trace(go.Scatter(
                    x=[derniere], y=[d.at[derniere, "war"]], mode="text", text=[f"  {nom.split()[-1]}"],
                    textposition="middle right", textfont={"color": couleur, "size": 11}, showlegend=False,
                    hoverinfo="skip"), row=ligne, col=colonne)
    # Étendue verticale fixée par les données : les étiquettes de texte faussent le calcul automatique de Plotly.
    valeurs = pd.concat([quartiles.loc[quartiles["position"].isin(positions), ["p25", "p75"]].stack(),
                         joueurs.loc[joueurs["position"].isin(positions), "war"].dropna()])
    marge = 0.05 * (valeurs.max() - valeurs.min()) if len(valeurs) else 0.05
    etendue_y = [valeurs.min() - marge, valeurs.max() + marge] if len(valeurs) else None
    fig.update_yaxes(range=etendue_y)
    if petits_multiples:
        for position, (ligne, colonne) in case.items():
            fig.add_hline(y=0, line={"color": "#888", "width": 1, "dash": "dot"}, row=ligne, col=colonne)
        fig.update_xaxes(tickvals=semaines, range=[0.5, semaines[-1] + 2])  # place pour les noms à droite
        fig.update_xaxes(title_text="Semaine", row=lignes)
        fig.update_yaxes(title_text="WAR", col=1)
        fig.update_layout(height=330 * lignes + 80, legend={"orientation": "h", "yanchor": "bottom", "y": 1.04,
                                                             "x": 0, "font": {"size": 11}})
    else:
        fig.add_hline(y=0, line={"color": "#888", "width": 1, "dash": "dot"})
        fig.update_xaxes(tickvals=semaines, title_text="Semaine", range=[0.5, semaines[-1] + 1.6])
        fig.update_yaxes(title_text="WAR de la semaine (victoires)", zeroline=False)
        fig.update_layout(height=520, legend={"orientation": "h", "yanchor": "bottom", "y": 1.02, "x": 0})
    fig.update_layout(hovermode="closest", margin={"t": 90, "b": 40})
    return fig


def graphique_war(hebdo: pd.DataFrame, joueurs: list[str], alertes: pd.DataFrame | None = None,
                  moyennes: pd.DataFrame | None = None) -> go.Figure:
    """WAR hebdomadaire (en haut) et cumulé (en bas) des joueurs choisis ; trous en bye et en absence.

    alertes : surlignées sur le WAR de la semaine par une bande large sous la courbe du joueur.
    moyennes : si fournie, la moyenne mobile de chaque joueur en pointillé.
    """
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.08,
                        subplot_titles=("WAR de la semaine", "WAR cumulé"))
    semaines = sorted(hebdo["semaine"].unique())
    legende_bandes = set()
    for i, nom in enumerate(joueurs):
        d = hebdo[hebdo["nom"] == nom].set_index("semaine").reindex(semaines)
        couleur = COULEURS[i % len(COULEURS)]
        if alertes is not None:
            for a in alertes[alertes["nom"] == nom].itertuples():
                y = d["war"].where((d.index >= a.debut) & (d.index <= a.fin))
                detail = (f"MM min {a.mm_min:.3f}" if a.type == "zone morte"
                          else f"baisse {a.baisse:.3f} sous {a.reference:.3f}")
                fig.add_trace(go.Scatter(
                    x=semaines, y=y, mode="lines+markers", connectgaps=False,
                    line={"color": BANDES[a.type], "width": 16}, marker={"size": 16, "color": BANDES[a.type]},
                    name=a.type.capitalize(), legendgroup=a.type, showlegend=a.type not in legende_bandes,
                    legendrank=2000,  # après les joueurs dans la légende
                    hovertemplate=f"<b>{nom}</b> · {a.type}<br>semaines {a.debut} à {a.fin} · {detail}"
                                  "<extra></extra>",
                ), row=1, col=1)
                legende_bandes.add(a.type)
        if moyennes is not None:
            mm = moyennes[moyennes["nom"] == nom].set_index("semaine")["mm"].reindex(semaines)
            fig.add_trace(go.Scatter(
                x=semaines, y=mm, mode="lines", connectgaps=False, legendgroup=nom, showlegend=False,
                line={"color": couleur, "width": 1.5, "dash": "dot"},
                hovertemplate=f"<b>{nom}</b><br>semaine %{{x}} · MM %{{y:.3f}}<extra></extra>",
            ), row=1, col=1)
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
    # Légende au-dessus du titre « WAR de la semaine », avec une marge haute pour ne pas le toucher.
    fig.update_layout(height=660, hovermode="closest", margin={"t": 90, "b": 40},
                      legend={"orientation": "h", "yanchor": "bottom", "y": 1.06, "x": 0})
    return fig


def indicateurs(resume: pd.DataFrame, equipe_moi: str, pseudo: str) -> None:
    equipes = (resume[resume["equipe_fantasy"] != AGENTS_LIBRES]
               .groupby("equipe_fantasy")["war_total"].sum().sort_values(ascending=False))
    rang = equipes.index.get_loc(equipe_moi) + 1 if equipe_moi in equipes.index else None
    a_moi = resume[resume["equipe_fantasy"] == equipe_moi]
    meilleur = a_moi.loc[a_moi["war_total"].idxmax()] if len(a_moi) else None

    c1, c2, c3 = st.columns(3)
    c1.metric(f"WAR total {de(pseudo)}", f"{a_moi['war_total'].sum():.2f}",
              help="Somme du WAR total des joueurs du roster actuel, positions filtrées.")
    c2.metric(f"Meilleur joueur {de(pseudo)}", meilleur["nom"] if meilleur is not None else "—",
              f"{meilleur['war_total']:.2f} WAR" if meilleur is not None else None, delta_color="off")
    c3.metric(f"Rang {de(pseudo)} dans la ligue", f"{rang} / {len(equipes)}" if rang else "—",
              help="Équipes classées par la somme du WAR total de leur roster actuel, positions filtrées.")


FUSEAU = ZoneInfo("America/Toronto")  # heure de l'Est, normale (UTC−5) ou avancée (UTC−4) selon la date
DELAI_MAJ = timedelta(minutes=5)      # délai minimum entre deux mises à jour des données (DEP-04)


def heure_est(moment: datetime, format: str = "%d/%m à %H:%M") -> str:
    """Date et heure en heure de l'Est. Un datetime sans fuseau est l'heure locale du serveur (UTC dans le cloud) :
    astimezone le convertit correctement dans les deux cas."""
    return moment.astimezone(FUSEAU).strftime(format)


@st.cache_data(ttl=3600, show_spinner=False)  # l'indicateur de chargement est dans main()
def donnees_saison(league_id: str) -> dict:
    """Saison en cours de la ligue rechargée depuis les API, une fois par heure au plus (DEP-02), un cache par
    ligue. league_id fait la clé du cache ; la ligue elle-même est celle du contexte, activée dans main()."""
    assert league_id == courant().league_id
    return preparer()


@st.cache_data(ttl=3600, show_spinner=False)
def comptes_utilisateur(nom: str) -> dict:
    """Utilisateur Sleeper, saison NFL en cours et ses ligues NFL de la saison (ErreurCompte sinon)."""
    u = comptes.utilisateur(nom)
    saison = comptes.saison_nfl()
    return {**u, "saison": saison, "ligues": comptes.ligues(u["user_id"], saison)}


@st.cache_data(ttl=3600, show_spinner=False)
def ouvrir_ligue(nom: str, league_id: str) -> dict:
    """Vérifie un couple (utilisateur, ligue), venu du menu ou d'un lien partagé : utilisateur existant, ligue
    existante et supportée, utilisateur gérant d'une équipe de la ligue. Rend le choix à garder en session."""
    u = comptes.utilisateur(nom)
    l = comptes.ligue(league_id)
    probleme = comptes.probleme(l)
    if probleme:
        raise comptes.ErreurCompte(probleme)
    if not comptes.membre(league_id, u["user_id"]):
        raise comptes.ErreurCompte(f"{u['display_name']} n'a pas d'équipe dans la ligue « {l.get('name')} ».")
    return {"user": u["username"], "user_id": u["user_id"], "pseudo": u["display_name"],
            "league_id": str(league_id), "ligue": l.get("name") or str(league_id), "saison": str(l.get("season")),
            "equipes": l.get("total_rosters"), "best_ball": comptes.best_ball(l)}


def de(pseudo: str) -> str:
    """« d'izzi », « de Douminic » : élision devant une voyelle ou un h."""
    return f"d'{pseudo}" if pseudo[:1].lower() in "aeiouyhàâéèêîôû" else f"de {pseudo}"


def mon_equipe() -> tuple[str, str]:
    """(pseudo, « Nom d'équipe (pseudo) ») de l'utilisateur connecté, dans la ligue courante."""
    pseudo = courant().pseudo
    try:
        return pseudo, nom_equipe(roster_id_moi())
    except (FileNotFoundError, LookupError, IndexError):
        return pseudo, pseudo


def choix_en_cours() -> dict | None:
    """Ligue et utilisateur choisis : ceux de la session, sinon ceux de l'adresse (lien partagé), vérifiés.
    None s'il n'y en a pas encore (page d'accueil) ; une erreur de lien est gardée pour l'accueil."""
    params = st.query_params
    nom = params.get(PARAM_USER) or params.get(PARAM_EQUIPE)
    league_id = params.get(PARAM_LIGUE) or (LIGUE_DEFAUT if params.get(PARAM_EQUIPE) else None)
    choix = st.session_state.get("choix")
    if choix and (not nom or (nom.lower(), league_id) == (choix["user"].lower(), choix["league_id"])):
        return choix
    if nom and league_id:  # lien partagé, ou adresse modifiée à la main
        try:
            with st.spinner(f"Ouverture de la ligue pour {nom}…"):
                st.session_state["choix"] = ouvrir_ligue(nom.strip().lower(), str(league_id).strip())
            return st.session_state["choix"]
        except comptes.ErreurCompte as erreur:
            st.session_state["erreur_lien"] = str(erreur)
            st.session_state["nom_saisi"] = nom
            st.query_params.clear()
    return None


def page_accueil() -> None:
    """Nom d'utilisateur Sleeper → ses ligues NFL de la saison → choix de la ligue."""
    st.title("Analyste dynasty")
    st.markdown("Le **WAR** (victoires au-dessus du remplaçant) de chaque joueur de ta ligue et l'**alignement "
                "optimal** de ta semaine, calculés à partir de tes données Sleeper.")
    if "erreur_lien" in st.session_state:
        st.error(f"Le lien n'a pas pu être ouvert : {st.session_state.pop('erreur_lien')}")
    with st.form("formulaire_compte"):
        nom = st.text_input("Ton nom d'utilisateur Sleeper", value=st.session_state.get("nom_saisi", ""),
                            placeholder="ex. izzi", help="Celui de ton profil Sleeper, pas le nom de ton équipe.")
        chercher = st.form_submit_button("Chercher mes ligues", type="primary")
    if chercher:
        st.session_state["nom_saisi"] = nom
        st.session_state.pop("compte", None)
        try:
            with st.spinner("Recherche du compte et de ses ligues sur Sleeper…"):
                st.session_state["compte"] = comptes_utilisateur(nom.strip().lower())
        except comptes.ErreurCompte as erreur:
            st.error(str(erreur))
    compte = st.session_state.get("compte")
    if not compte:
        return
    ligues = {l["league_id"]: l for l in compte["ligues"]}
    def libelle(lid: str) -> str:
        l = ligues[lid]
        details = [f"{l.get('total_rosters')} équipes"] + (["best ball"] if comptes.best_ball(l) else [])
        probleme = comptes.probleme(l)
        return f"{l.get('name')} ({', '.join(details)})" + (" — non supportée" if probleme else "")
    st.success(f"{compte['display_name']} : {len(ligues)} ligue{'s' if len(ligues) > 1 else ''} NFL en "
               f"{compte['saison']}.")
    lid = st.selectbox("Ta ligue", list(ligues), format_func=libelle)
    probleme = comptes.probleme(ligues[lid])
    if probleme:
        st.warning(probleme)
    if st.button("Ouvrir cette ligue", type="primary", disabled=bool(probleme)):
        try:
            with st.spinner("Vérification de la ligue…"):
                st.session_state["choix"] = ouvrir_ligue(compte["username"].lower(), lid)
        except comptes.ErreurCompte as erreur:
            st.error(str(erreur))
            return
        st.query_params.from_dict({PARAM_USER: compte["username"], PARAM_LIGUE: lid})
        st.rerun()


def barre_ligue(choix: dict) -> None:
    """Ligue et équipe en cours dans la barre latérale, lien à partager et bouton pour changer de ligue."""
    barre = st.sidebar.container(border=True)
    barre.markdown(f"**{choix['ligue']}** · {choix['saison']}  \n{mon_equipe()[1]}")
    if barre.button("Changer de ligue", icon=":material/swap_horiz:", width="stretch"):
        for cle in ("choix", "compte"):
            st.session_state.pop(cle, None)
        st.session_state["nom_saisi"] = choix["user"]
        st.query_params.clear()
        st.rerun()


def barre_mise_a_jour(maj: datetime | None) -> None:
    """Heure des données et bouton « Mettre à jour les données », dans la barre latérale de chaque page (DEP-04).
    maj : heure de la dernière mise à jour réussie, None si on ne la connaît pas."""
    barre = st.sidebar.container(border=True)
    if maj is not None:
        barre.caption(f"Données Sleeper et nflverse du **{heure_est(maj)}** (heure de l'Est). Rechargées "
                      "automatiquement au plus une fois par heure.")
    if barre.button("Mettre à jour les données", icon=":material/refresh:", width="stretch",
                    help="Relit Sleeper et nflverse, puis recalcule le WAR et les projections (environ 15 "
                         "secondes). Au plus une fois toutes les 5 minutes."):
        prochaine = maj + DELAI_MAJ if maj is not None else None
        if prochaine is not None and datetime.now(timezone.utc) < prochaine:
            attente = (prochaine - datetime.now(timezone.utc)).total_seconds() / 60
            barre.warning(f"Données mises à jour il y a moins de 5 minutes : prochaine mise à jour possible à "
                          f"{heure_est(prochaine, '%H:%M')} (dans {max(attente, 1):.0f} min).")
        else:
            ctx = courant()
            donnees_saison.clear(ctx.league_id)  # cette ligue seulement : les autres gardent leur cache
            optimisation.clear(ctx.league_id, ctx.user_id)  # l'optimiseur relit les projections recalculées
            st.rerun()


def page_war():
    st.title("WAR : victoires au-dessus du remplaçant")

    if not WAR_HEBDO.exists():
        st.error("Les données de cette ligue sont introuvables : le chargement de la saison a échoué (voir le message "
                 "plus haut).")
        st.stop()
    hebdo, resume = charger(WAR_HEBDO.resoudre(), WAR_HEBDO.stat().st_mtime)  # chemin de la ligue : clé du cache
    semaines = hebdo["semaine"]
    st.caption(f"Semaines {semaines.min()} à {semaines.max()} · {len(resume)} joueurs · données du "
               f"{heure_est(datetime.fromtimestamp(WAR_HEBDO.stat().st_mtime, timezone.utc))} (heure de l'Est) · "
               "équipe fantasy = roster actuel")

    # Barre latérale : chaque widget renvoie sa valeur courante à chaque exécution du script.
    equipes = sorted(e for e in resume["equipe_fantasy"].unique() if e != AGENTS_LIBRES)
    pseudo, equipe_moi = mon_equipe()
    with st.sidebar:
        st.header("Filtres")
        positions_dispo = ["QB", "RB", "WR", "TE"]
        positions = st.multiselect("Positions", positions_dispo, default=positions_dispo)
        options = [TOUTE_LA_LIGUE] + equipes + [AGENTS_LIBRES]
        equipe = st.selectbox("Équipe du classement", options,
                              index=options.index(equipe_moi) if equipe_moi in options else 0)
        recherche = st.text_input("Rechercher un joueur", placeholder="ex. Lamb")
        st.header("Alertes")
        fenetre = st.slider("Moyenne mobile (matchs)", 2, 5, FENETRE)
        duree_min = st.slider("Zone morte : durée minimale (matchs)", 2, 6, DUREE_MIN)
        seuil_zone = st.slider("Zone morte : seuil de WAR", -0.05, 0.05, SEUIL_ZONE, 0.01,
                               help="0 = niveau du remplaçant.")
        seuil_chute = st.slider("Chute : baisse minimale sous la référence", 0.04, 0.20, SEUIL_CHUTE, 0.01,
                                help=f"En victoires par match, référence = moyenne d'au moins {REF_MIN} matchs "
                                     "avant la fenêtre.")

    par_position = resume[resume["position"].isin(positions)]
    indicateurs(par_position, equipe_moi, pseudo)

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

    st.subheader("WAR par position")
    col_position, col_mesure, col_nombre = st.columns([2, 3, 3])
    position = col_position.radio("Position", ["QB", "RB", "WR", "TE"], horizontal=True, key="position_barres")
    mesure = col_mesure.radio("Mesure", list(MESURES), format_func=lambda m: MESURES[m].split(" (")[0],
                              horizontal=True, key="mesure_barres")
    nb_position = len(joueurs_position(resume, position, mesure))
    nombre = col_nombre.slider("Joueurs affichés (les meilleurs d'abord)", 10, nb_position, nb_position,
                               key=f"nombre_{position}_{mesure}")
    col_tiers, col_seuil = st.columns([2, 6])
    avec_tiers = col_tiers.toggle("Tiers et chutes", value=True, key="tiers")
    par_match = mesure == "war_par_match"
    seuil_tier = col_seuil.slider(
        "Chute minimale entre deux joueurs voisins" + (" (victoires par match)" if par_match else " (victoires)"),
        *((0.004, 0.030, SEUIL_TIER[mesure], 0.001) if par_match else (0.04, 0.30, SEUIL_TIER[mesure], 0.01)),
        format="%.3f" if par_match else "%.2f", key=f"seuil_tier_{mesure}", disabled=not avec_tiers,
        help="Un écart au moins égal entre deux joueurs voisins du classement ouvre un nouveau tier.")
    st.plotly_chart(graphique_position(resume, position, nombre, equipe_moi, mesure,
                                       seuil_tier if avec_tiers else None), width="stretch")
    st.caption(f"Tous les joueurs de la ligue à ce poste, agents libres compris ; ceux {de(pseudo)} en bleu. "
               + (f"WAR par match : joueurs avec au moins {MIN_MATCHS_ECART} matchs joués seulement. "
                  if mesure == "war_par_match" else "")
               + f"Les noms s'affichent sous les barres à {NOMS_MAX} joueurs ou moins.")
    if avec_tiers:
        d = joueurs_position(resume, position, mesure).head(nombre)
        d = d.join(tiers(d[mesure], seuil_tier))
        t = resume_tiers(d, mesure, seuil_tier, equipe_moi)
        fmt = "%.3f" if par_match else "%.2f"
        st.caption(f"Traits rouges : chutes d'au moins {seuil_tier:{'.3f' if par_match else '.2f'}} entre deux "
                   f"joueurs voisins. Fond vert : tier plat, dont tous les joueurs tiennent dans la hauteur d'une "
                   "chute : ils se valent.")
        st.dataframe(
            t, hide_index=True, width="stretch",
            column_config={
                "tier": st.column_config.NumberColumn("Tier"),
                "joueurs": st.column_config.NumberColumn("Joueurs"),
                "de": "Du premier…", "a": "…au dernier",
                "haut": st.column_config.NumberColumn("WAR haut", format=fmt),
                "bas": st.column_config.NumberColumn("WAR bas", format=fmt),
                "pas": st.column_config.NumberColumn("Baisse moyenne par rang", format="%.3f" if not par_match
                                                     else "%.4f"),
                "zone": "Zone",
                "chute": st.column_config.NumberColumn("Chute vers le tier suivant", format=fmt),
                "moi": f"Joueurs {de(pseudo)}",
            },
        )

    st.subheader(f"WAR hebdomadaire par position : médiane et joueurs {de(pseudo)}")
    tous_moi = (resume[(resume["equipe_fantasy"] == equipe_moi) & resume["position"].isin(positions)]
                .sort_values("war_total", ascending=False)["nom"].tolist())
    col_joueurs, col_mode = st.columns([4, 1])
    # Par défaut, les 2 meilleurs joueurs d'izzi de chaque position (WAR total) : au-delà, les lignes s'emmêlent.
    defaut_moi = (resume[resume["nom"].isin(tous_moi)].sort_values("war_total", ascending=False)
                  .groupby("position").head(2)["nom"].tolist())
    joueurs_moi = col_joueurs.multiselect(f"Joueurs {de(pseudo)} superposés", tous_moi, default=defaut_moi,
                                          key=f"joueurs_moi_{pseudo}_{'-'.join(positions)}",
                                          help="Par défaut, les 2 meilleurs de chaque position au WAR total.")
    petits_multiples = col_mode.toggle("Un graphique par position", value=False)
    if positions:
        st.plotly_chart(graphique_bandes(hebdo, positions, joueurs_moi, petits_multiples), width="stretch")
        st.caption("Tirets = médiane des joueurs des rosters de la ligue qui ont joué la semaine ; bande = du 25e au "
                   f"75e percentile. Lignes pleines = joueurs {de(pseudo)}, interrompues en bye et en absence. "
                   "Positions : celles du filtre de la barre latérale.")
    else:
        st.info("Choisis au moins une position dans la barre latérale.")

    st.subheader("WAR semaine par semaine")
    tous = resume.sort_values("war_total", ascending=False)["nom"].tolist()
    joueurs = st.multiselect(
        f"Joueurs (jusqu'à {MAX_JOUEURS})", tous, default=classement["nom"].head(3).tolist(),
        max_selections=MAX_JOUEURS, help="Par défaut, les 3 premiers du classement filtré.")
    alertes, moyennes = detecter_alertes(hebdo, fenetre, duree_min, seuil_zone, seuil_chute)
    if joueurs:
        avec_mm = st.checkbox("Afficher la moyenne mobile", value=False)
        st.plotly_chart(graphique_war(hebdo, joueurs, alertes, moyennes if avec_mm else None), width="stretch")
        st.caption("Trou dans la courbe = semaine de bye ou absence (pas de WAR). Ligne pointillée grise = niveau "
                   "du remplaçant. Bandes : grise = zone morte, jaune = chute.")
    else:
        st.info("Choisis au moins un joueur.")

    a_afficher = (alertes[alertes["nom"].isin(classement["nom"])]
                  .sort_values(["en_cours", "fin", "duree"], ascending=False))
    st.subheader(f"Alertes · {equipe} · {len(a_afficher)}")
    if a_afficher.empty:
        st.info("Aucune alerte avec ces réglages.")
    else:
        a_afficher = a_afficher.assign(semaines=a_afficher["debut"].astype(str) + "–" + a_afficher["fin"].astype(str))
        # Référence et baisse n'existent que pour les chutes : en texte, pour une case vide (et non « None »)
        # sur les zones mortes. Toutes les valeurs ont 3 décimales, le tri du texte suit donc l'ordre des nombres.
        for colonne in ("reference", "baisse"):
            a_afficher[colonne] = a_afficher[colonne].map(lambda x: "" if pd.isna(x) else f"{x:.3f}")
        st.dataframe(
            a_afficher[["nom", "equipe_fantasy", "type", "semaines", "duree", "mm_min", "reference", "baisse",
                        "en_cours"]],
            hide_index=True, width="stretch",
            column_config={
                "nom": "Joueur", "equipe_fantasy": "Équipe", "type": "Type", "semaines": "Semaines",
                "duree": st.column_config.NumberColumn("Durée", help="Matchs consécutifs signalés"),
                "mm_min": st.column_config.NumberColumn("MM la plus basse", format="%.3f"),
                "reference": st.column_config.TextColumn("Référence",
                                                         help="Chute : moyenne des matchs avant la fenêtre"),
                "baisse": st.column_config.TextColumn("Baisse"),
                "en_cours": st.column_config.CheckboxColumn("En cours", help="Va jusqu'au dernier match joué"),
            },
        )


@st.cache_data(ttl=300, show_spinner="Lecture du roster Sleeper et optimisation…")
def optimisation(league_id: str, user_id: str) -> dict:
    """Optimiseur de l'équipe de l'utilisateur dans la ligue (celle du contexte), gardé 5 minutes par couple."""
    assert (league_id, user_id) == (courant().league_id, courant().user_id)
    return calculer()


COULEUR_CHANGEMENT = {"sort": "#fde0df", "entre": "#d9f2e3", "change de case": "#e3ecfa"}
# Texte foncé sur les fonds clairs de surlignage : en thème sombre, Streamlit écrit en blanc, illisible sur ces fonds.
TEXTE_SURLIGNE = "color: #1f1f1f"
SYMBOLE = {"sort": "▼ sort", "entre": "▲ entre", "change de case": "↔ change de case", "": ""}


def comparaison(r: dict) -> pd.DataFrame:
    """Une ligne par case : titulaire actuel et titulaire recommandé, leurs points projetés et le changement."""
    d = r["d"]
    par_id = d.set_index("sleeper_id")
    recommandes = d[d["case"] != ""].set_index("ordre")
    case_actuelle = {pid: k for k, pid in enumerate(r["alignement_actuel"]) if pid}
    lignes = []
    for k, c in enumerate(r["cases"]):
        pid = r["alignement_actuel"][k]
        ligne = {"case": c["case"], "actuel": "(vide)", "pts_actuel": 0.0, "chg_actuel": "",
                 "recommande": "(vide)", "pts_recommande": 0.0, "chg_recommande": ""}
        if pid:
            j = par_id.loc[pid]
            alerte = " ⚠" if j["blessure"] in A_SURVEILLER else ""
            ligne["actuel"] = f"{j['nom']}{alerte}" + (f" — {j['ecarte']}" if j["ecarte"] else "")
            ligne["pts_actuel"] = 0.0 if j["ecarte"] else j["projection"]
            if j["case"] == "":
                ligne["chg_actuel"] = "sort"
            elif j["ordre"] != k and r["cases"][j["ordre"]]["case"] != c["case"]:
                ligne["chg_actuel"] = "change de case"
        if k in recommandes.index:
            j = recommandes.loc[k]
            ligne["recommande"] = j["nom"] + (" ⚠" if j["blessure"] in A_SURVEILLER else "")
            ligne["pts_recommande"] = j["projection"]
            if j["sleeper_id"] not in case_actuelle:
                ligne["chg_recommande"] = "entre"
            elif r["cases"][case_actuelle[j["sleeper_id"]]]["case"] != c["case"]:
                ligne["chg_recommande"] = "change de case"
        lignes.append(ligne)
    return pd.DataFrame(lignes)


def section_victoire(r: dict) -> None:
    """Alignements « points max » et « victoire max » côte à côte, probabilités de victoire et explication."""
    st.subheader("Points max ou victoire max")
    if r["victoire"] is None:
        st.info(f"Mode victoire max indisponible : {r['pseudo']} n'a pas d'adversaire cette semaine dans Sleeper "
                "(éliminé des séries, semaine de repos, ou ligue sans matchs face à face).")
        return
    d, adv, v = r["d"], r["adversaire"], r["victoire"]
    tableau = v["tableau"]
    st.caption(f"Adversaire : **{adv['nom']}**, {adv['mu']:.1f} pts projetés (écart-type {adv['variance'] ** 0.5:.1f}), "
               "en supposant qu'il aligne son meilleur alignement par points.")
    differents = tableau.iloc[0]["titulaires"] ^ tableau.iloc[v["choix"]]["titulaires"]
    colonnes = st.columns(2)
    for col, (titre, case, ordre, ligne) in zip(colonnes, [
            ("Points max", "case", "ordre", tableau.iloc[0]),
            ("Victoire max", "case_victoire", "ordre_victoire", tableau.iloc[v["choix"]])]):
        col.markdown(f"**{titre}**")
        a, b = col.columns(2)
        a.metric("Probabilité de victoire", f"{ligne['p_victoire']:.1%}")
        b.metric("Points projetés", f"{ligne['points']:.1f}", help=f"Écart-type d'équipe {ligne['ecart_type']:.1f}")
        vue = d[d[case] != ""].sort_values(ordre)[[case, "nom", "projection", "ecart_type"]]
        jaune = vue.index.isin(list(differents))
        col.dataframe(
            vue.style.apply(lambda l: [f"background-color: #fff3c4; {TEXTE_SURLIGNE}" if jaune[vue.index.get_loc(l.name)] else ""]
                            * len(l), axis=1),
            hide_index=True, width="stretch", height=35 * len(vue) + 38,
            column_config={case: "Case", "nom": "Joueur",
                           "projection": st.column_config.NumberColumn("Pts", format="%.1f"),
                           "ecart_type": st.column_config.NumberColumn("σ", format="%.1f",
                                                                       help="Écart-type hebdomadaire du joueur")})
    (st.info if v["choix"] == 0 else st.warning)(explication_victoire(r))
    with st.expander(f"Les {N_ALIGNEMENTS} meilleurs alignements par points et leur probabilité de victoire"):
        st.dataframe(tableau.drop(columns="titulaires"), hide_index=True, width="stretch",
                     column_config={"rang": "Rang", "points": st.column_config.NumberColumn("Pts", format="%.1f"),
                                    "ecart_type": st.column_config.NumberColumn("σ équipe", format="%.1f"),
                                    "p_victoire": st.column_config.NumberColumn("P(victoire)", format="percent")})
    st.caption(f"P(victoire) = Φ((μ {r['pseudo']} − μ adversaire) / √(σ² {r['pseudo']} + σ² adversaire)), scores des joueurs supposés "
               "indépendants. L'écart-type de chaque joueur est rétréci vers celui de sa position (projections.py) : "
               "les écarts entre joueurs restent faibles, et les deux modes diffèrent rarement.")


def page_alignement():
    pseudo, _ = mon_equipe()
    ctx = courant()
    st.title(f"Alignement optimal {de(pseudo)}")
    if st.session_state.get("choix", {}).get("best_ball"):
        st.info("Ligue best ball : Sleeper aligne lui-même, après les matchs, les joueurs qui ont marqué le plus. "
                "Il n'y a pas d'alignement à fixer ; la page montre le meilleur alignement projeté de la semaine.")
    col_titre, col_bouton = st.columns([5, 1])
    if col_bouton.button("Actualiser", help="Relit le roster Sleeper et relance l'optimiseur."):
        optimisation.clear(ctx.league_id, ctx.user_id)
    try:
        r = optimisation(ctx.league_id, ctx.user_id)
    except Exception as erreur:  # API Sleeper ou nflverse injoignable, fichier manquant
        st.error(f"L'optimiseur n'a pas pu tourner : {erreur}. Réessaie avec « Actualiser ».")
        st.stop()
    t = comparaison(r)
    total_actuel, total_recommande = t["pts_actuel"].sum(), t["pts_recommande"].sum()
    d = r["d"]
    entrent = d[(d["case"] != "") & ~d["sleeper_id"].isin(r["alignement_actuel"])]
    sortent = d[d["sleeper_id"].isin(r["alignement_actuel"]) & (d["case"] == "")]

    col_titre.caption(
        f"Semaine {r['semaine']} · heures de l'Est · roster lu le {heure_est(r['maj_roster'])} ({r['source']}) · "
        + (f"statuts de blessure Sleeper lus avec les projections le {heure_est(r['maj_joueurs'])} · "
           if r["source_projections"]["sleeper"] else
           f"statuts de blessure de la base des joueurs Sleeper du {heure_est(r['maj_joueurs'])} · ")
        + (f"projections Sleeper (barème de la ligue) lues le {heure_est(r['maj_projections'])}"
           if r["source_projections"]["sleeper"] else
           f"projections maison du {heure_est(r['maj_projections'])} (Sleeper injoignable)")
        + f" · équipes en bye : {', '.join(sorted(r['bye'])) or 'aucune'}")
    if not r["source_projections"]["sleeper"]:
        st.warning(f"Projections Sleeper indisponibles ({r['source_projections']['erreur']}) : l'optimiseur utilise "
                   "la projection maison, moins précise (5,3 points d'erreur moyenne contre 5,0).")
    if st.session_state.get("choix", {}).get("best_ball"):
        # Pas d'alignement actuel à comparer : Sleeper ne le remplit qu'après les matchs.
        st.metric("Meilleur alignement projeté", f"{total_recommande:.1f} pts")
        st.dataframe(t[["case", "recommande", "pts_recommande"]], hide_index=True, width="stretch",
                     height=35 * len(t) + 38,
                     column_config={"case": "Case", "recommande": "Joueur",
                                    "pts_recommande": st.column_config.NumberColumn("Pts projetés", format="%.1f")})
        return
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Gain projeté", f"{total_recommande - total_actuel:+.1f} pts")
    c2.metric("Alignement actuel", f"{total_actuel:.1f} pts")
    c3.metric("Alignement recommandé", f"{total_recommande:.1f} pts")
    c4.metric("Changements", f"{len(entrent)} entrée{'s' if len(entrent) > 1 else ''}")
    if len(entrent) or len(sortent):
        st.markdown("**À faire dans Sleeper** : faire entrer "
                    + ", ".join(f"**{n}** ({p:.1f})" for n, p in zip(entrent["nom"], entrent["projection"]))
                    + " ; faire sortir "
                    + ", ".join(f"**{n}**" + (f" ({e})" if e else f" ({p:.1f})")
                                for n, p, e in zip(sortent["nom"], sortent["projection"], sortent["ecarte"])) + ".")
    else:
        st.success("L'alignement actuel est déjà l'alignement optimal.")

    def couleurs(ligne):
        fond_a = COULEUR_CHANGEMENT.get(ligne["chg_actuel"], "")
        fond_r = COULEUR_CHANGEMENT.get(ligne["chg_recommande"], "")
        return [""] + [f"background-color: {fond_a}; {TEXTE_SURLIGNE}" if fond_a else ""] * 3 \
            + [f"background-color: {fond_r}; {TEXTE_SURLIGNE}" if fond_r else ""] * 3

    vue = t.assign(chg_actuel=t["chg_actuel"].map(SYMBOLE), chg_recommande=t["chg_recommande"].map(SYMBOLE))
    styles = vue.style.apply(lambda l: couleurs(t.loc[l.name]), axis=1)
    st.subheader("Actuel dans Sleeper et recommandé, case par case")
    st.dataframe(
        styles, hide_index=True, width="stretch", height=35 * len(t) + 38,
        column_order=["case", "actuel", "pts_actuel", "chg_actuel", "recommande", "pts_recommande",
                      "chg_recommande"],
        column_config={
            "case": "Case",
            "actuel": "Actuel (Sleeper)",
            "pts_actuel": st.column_config.NumberColumn("Pts", format="%.1f", help="0 si le joueur est exclu"),
            "chg_actuel": "",
            "recommande": "Recommandé",
            "pts_recommande": st.column_config.NumberColumn("Pts", format="%.1f"),
            "chg_recommande": "",
        },
    )
    st.caption("Rouge : sort de l'alignement · vert : entre · bleu : reste titulaire mais change de case · "
               "⚠ : Questionable ou Doubtful. Points projetés par Sleeper au barème de la ligue (OPT-08 ; projection "
               "maison pour un joueur que Sleeper ne projette pas). Ils se trompent de 5 points en moyenne : un écart "
               "de 1 ou 2 points reste un choix serré. Les projections bougent jusqu'au coup d'envoi : « Actualiser » "
               "les relit.")

    section_victoire(r)

    douteux = d[(d["case"] != "") & d["blessure"].isin(A_SURVEILLER)].sort_values("ordre")
    if len(douteux):
        st.subheader("Joueurs incertains et remplaçants de secours")
        for i, j in douteux.iterrows():
            plan = r["plans"][i]
            st.warning(f"**{j['nom']}** ({j['case']}, {j['blessure']}, {j['projection']:.1f} pts) : s'il ne joue "
                       f"pas, {texte_plan(plan)}. Perte : {plan['perte']:+.1f} pt.", icon="⚠️")
        st.caption("Chaque plan suppose un seul forfait. Un joueur est verrouillé au coup d'envoi de son match : un "
                   "plan qui déplace un autre titulaire n'est possible que si son match n'a pas commencé.")

    exclus = d[d["ecarte"] != ""].sort_values(["ecarte", "projection"], ascending=[True, False])
    with st.expander(f"Joueurs exclus ({len(exclus)}) et banc disponible"):
        st.dataframe(exclus[["nom", "equipe_nfl", "projection", "ecarte"]], hide_index=True, width="stretch",
                     column_config={"nom": "Joueur", "equipe_nfl": "Équipe",
                                    "projection": st.column_config.NumberColumn("Pts projetés", format="%.1f"),
                                    "ecarte": "Raison"})
        banc = d[(d["case"] == "") & (d["ecarte"] == "")].sort_values("projection", ascending=False)
        st.dataframe(banc[["nom", "equipe_nfl", "projection", "blessure"]], hide_index=True, width="stretch",
                     column_config={"nom": "Banc disponible", "equipe_nfl": "Équipe",
                                    "projection": st.column_config.NumberColumn("Pts projetés", format="%.1f"),
                                    "blessure": "Statut"})


def main():
    st.set_page_config(page_title="Analyste dynasty", layout="wide")
    nettoyer_ligues()  # au démarrage du serveur seulement : data/ligues/ repart de zéro
    choix = choix_en_cours()
    if choix is None:
        page_accueil()
        return
    activer(choix["league_id"], choix["user_id"], choix["pseudo"])
    st.query_params.from_dict({PARAM_USER: choix["user"], PARAM_LIGUE: choix["league_id"]})  # lien à partager
    maj = None
    try:
        with st.spinner(f"Chargement de « {choix['ligue']} » : Sleeper et nflverse, puis calcul du WAR et des "
                        "projections (environ 15 secondes, un peu plus au premier chargement d'une ligue)…",
                        show_time=True):
            maj = donnees_saison(choix["league_id"])["maj"]
    except Exception as erreur:  # API injoignable : on garde les fichiers de la ligue s'ils existent
        st.warning(f"La saison n'a pas pu être rechargée depuis les API ({erreur}). "
                   + ("Les données affichées sont celles du dernier chargement." if WAR_HEBDO.exists() else ""))
        if WAR_HEBDO.exists():
            maj = datetime.fromtimestamp(WAR_HEBDO.stat().st_mtime, timezone.utc)
    barre_ligue(choix)
    barre_mise_a_jour(maj)
    st.navigation([st.Page(page_war, title="WAR", default=True),
                   st.Page(page_alignement, title="Alignement optimal", url_path="alignement")]).run()


main()
