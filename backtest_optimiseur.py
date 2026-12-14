"""Backtest de l'optimiseur d'alignement sur la saison d'izzi (OPT-07, projections Sleeper OPT-08).

Utilisation :
    python backtest_optimiseur.py
    → data/processed/backtest_optimiseur.csv  (une ligne par semaine)
    → graphiques/20_backtest_optimiseur.png    (gain cumulé en points, projections Sleeper et projection maison,
                                                 victoires gagnées ou perdues marquées)
    → affiche les sources de fuite et comment chacune est traitée, le tableau semaine par semaine, le gain total
      et le bilan en victoires

Principe : pour chaque semaine t déjà jouée, on refait le choix que l'optimiseur (OPT-03, OPT-04) aurait proposé
avant les matchs de t, avec les seules informations disponibles à ce moment, puis on le juge sur ce qui s'est
vraiment passé :
    points recommandés = vrais points Sleeper des 11 titulaires recommandés
    points réels       = vrais points Sleeper des titulaires qu'izzi a réellement alignés (= son score de t)
    gain               = points recommandés − points réels
    victoire           = comparaison avec le vrai score de l'adversaire de t (même matchup_id) ; l'alignement de
                         l'adversaire ne change pas. « gagnée » = défaite réelle qui serait devenue une victoire,
                         « perdue » = l'inverse.
La semaine 1 est sautée : aucun match de la saison n'est joué avant elle, donc aucune projection.

Ce que l'optimiseur sait avant la semaine t :
- projections (scénario principal, OPT-08) : celles de Sleeper pour la semaine t, au barème de la ligue
  (projections_sleeper.py, cache data/raw/projections_sleeper/) ; un joueur absent des projections Sleeper prend
  la projection maison ;
- projection maison (comparaison) : projections.moyennes_avant / projeter sur les matchs joués des semaines < t
  (war_hebdo.csv), rétrécies vers les points par match de la saison précédente (historique.csv, connue avant la
  saison) ;
- roster : les joueurs d'izzi dans le matchup Sleeper de t (le roster au moment des matchs, IR et taxi compris) ;
- bye : équipe NFL du joueur en t (effectifs hebdomadaires) sans match au calendrier, connu des mois à l'avance ;
- blessures : rapport officiel nflverse de la semaine t (load_injuries, publié le vendredi, avant les matchs du
  dimanche) : Out exclu, Questionable et Doubtful alignables ; effectifs hebdomadaires nflverse : statut RES
  (IR, PUP, NFI, suspendu), DEV (practice squad), CUT, RET, EXE exclus, comme un joueur absent de tout effectif ;
- inactifs du jour de match (statut INA des effectifs) : annoncés 90 minutes avant chaque match, donc avant que le
  joueur soit verrouillé dans Sleeper. Scénario principal : ils sont exclus, comme izzi pouvait le faire en réglant
  son alignement au dernier moment. Scénario « vendredi » : ils restent alignables (rapport du vendredi seul) ;
  il est affiché en comparaison. Sans eux, l'optimiseur aligne des Questionable finalement inactifs (0 point) que
  le vrai gérant avait mis sur le banc : la comparaison serait injuste pour l'optimiseur ;
- taxi : les joueurs actuellement dans le taxi squad d'izzi (l'historique du taxi n'existe pas dans Sleeper).

Sources de fuite du futur, et traitement (aussi affichées à l'exécution) :
1. statuts de blessure Sleeper (injury_status) : ce sont ceux d'aujourd'hui → non utilisés, remplacés par le
   rapport de blessures de la semaine t ;
2. statut « absent » de war_hebdo.csv : constaté après le match (le joueur n'a ni stats ni snaps) → jamais utilisé.
   Le statut INA, lui, est public avant le match (voir plus haut) : utilisé dans le scénario principal seulement.
   Un titulaire recommandé qui n'a finalement pas joué compte ses vrais 0 point ;
3. projections : seules les semaines < t servent (contrôlé à chaque semaine : la projection calculée avec toute la
   saison doit être identique à celle calculée sur les seules semaines < t) ;
4. réglages choisis sur toute la saison : POIDS_RECENT = 0,1 (OPT-01) a été choisi sur les semaines 2 à 13, donc
   en voyant les semaines rejouées ici → fuite faible, non corrigée : la moyenne saison seule (poids 0) est
   affichée en comparaison. De même, le poids de l'a priori (A_PRIORI_MATCHS = 3) a été choisi sur l'erreur de
   toute la ligue aux semaines 2 à 13 : fuite faible (plateau de 2 à 4 matchs), affichée avec le résultat sans
   a priori. Les écarts-types d'OPT-06 ne servent pas ici (mode points max seulement) ;
5. effectifs hebdomadaires : le statut RES de la semaine t peut inclure une mise en IR décidée après le match de t
   (date exacte de l'instantané inconnue) → fuite possible, rare : comptée et affichée ;
6. taxi squad actuel appliqué à toutes les semaines → approximation (pas une fuite d'information sur les points) ;
7. positions Sleeper actuelles (fantasy_positions) → stables, fuite négligeable.
8. projections Sleeper des semaines passées : horodatées environ 35 h après le coup d'envoi ; vérifié qu'elles ne
   sont pas recalées sur les résultats (projections_sleeper.py). Elles intègrent déjà les inactifs du jour de
   match : le scénario « vendredi seul » ne change rien avec elles. En usage réel, il faut lancer l'optimiseur
   près du coup d'envoi pour disposer de la même information.
Le « maximum possible » (meilleur alignement avec les vrais points) est affiché pour situer le résultat : il
utilise le futur par définition et ne sert à aucune décision.
"""

from pathlib import Path

import nflreadpy as nfl
import numpy as np
import pandas as pd
import plotly.graph_objects as go

from equipe import charger_joueurs
from optimiseur import RESTER, optimiser
from projections_sleeper import bareme, points_projetes
from projections import A_PRIORI_MATCHS, POIDS_RECENT, a_priori_saison_precedente, moyennes_avant, projeter
from rapport import MOI
from regles_alignement import ROSTER_JOUEURS, lire_regles, positions_joueur
from war import SORTIE as WAR_HEBDO
from war_distributions import roster_id_moi

POINTS_SEMAINES = Path("data/clean/points_semaines.parquet")
SORTIE = Path("data/processed/backtest_optimiseur.csv")
GRAPHIQUE = Path("graphiques/20_backtest_optimiseur.png")
HORS_EFFECTIF = {"RES": "réserve NFL (IR, PUP, suspendu)", "DEV": "practice squad", "CUT": "libéré",
                 "RET": "retraité", "EXE": "exempté"}
RAPPORT_EXCLUS = {"Out"}  # rapport officiel : Questionable et Doubtful restent alignables, comme dans l'optimiseur


def contexte_nflverse(saison: int) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Calendrier, effectifs hebdomadaires (sleeper_id, semaine → équipe, statut) et rapport de blessures
    (sleeper_id, semaine → statut du rapport), saison régulière."""
    calendrier = nfl.load_schedules([saison]).to_pandas()
    calendrier = calendrier[calendrier["game_type"] == "REG"]
    effectifs = nfl.load_rosters_weekly([saison]).to_pandas()
    effectifs = effectifs[effectifs["game_type"] == "REG"].dropna(subset=["sleeper_id"])
    effectifs["sleeper_id"] = effectifs["sleeper_id"].astype(str).str.replace(r"\.0$", "", regex=True)
    gsis_sleeper = effectifs.drop_duplicates("gsis_id").set_index("gsis_id")["sleeper_id"]
    effectifs = effectifs.drop_duplicates(["sleeper_id", "week"], keep="last").set_index(["sleeper_id", "week"])
    rapport = nfl.load_injuries([saison]).to_pandas()
    rapport = rapport[rapport["game_type"] == "REG"].dropna(subset=["report_status"])
    rapport["sleeper_id"] = rapport["gsis_id"].map(gsis_sleeper)
    rapport = rapport.dropna(subset=["sleeper_id"]).drop_duplicates(["sleeper_id", "week"], keep="last")
    return calendrier, effectifs[["team", "status"]], rapport.set_index(["sleeper_id", "week"])["report_status"]


def semaine_izzi(points: pd.DataFrame, semaine: int, rid: int) -> tuple[pd.DataFrame, float, str]:
    """Joueurs d'izzi en semaine t (vrais points, titulaire réel), score de l'adversaire et son roster_id."""
    s = points[points["semaine"] == semaine]
    moi = s[s["roster_id"] == rid]
    adv = s[(s["matchup_id"] == moi["matchup_id"].iloc[0]) & (s["roster_id"] != rid)]
    return moi, float(adv["points_equipe"].iloc[0]), int(adv["roster_id"].iloc[0])


def candidats_semaine(moi: pd.DataFrame, semaine: int, joues: pd.DataFrame,
                      a_priori: pd.DataFrame | None, ids_hebdo: pd.Series,
                      joueurs_sleeper: dict, effectifs: pd.DataFrame, rapport: pd.Series,
                      calendrier: pd.DataFrame, taxi: set[str], poids: float, inactifs: bool,
                      sleeper: pd.Series | None = None) -> pd.DataFrame:
    """Une ligne par joueur d'izzi en t : positions, projection d'avant t (Sleeper si `sleeper` est fourni et
    projette le joueur, sinon maison), raison d'être écarté (vide si alignable), vrais points et titulaire réel."""
    moyennes = moyennes_avant(joues, semaine, a_priori)
    seul_passe = moyennes_avant(joues[joues["semaine"] < semaine], semaine, a_priori)  # garde-fou anti-fuite
    if not moyennes.equals(seul_passe):
        raise AssertionError(f"semaine {semaine} : la projection dépend de semaines ≥ {semaine}")
    projection = projeter(moyennes, poids).rename(index=ids_hebdo).groupby(level=0).first()
    du_jour = calendrier[calendrier["week"] == semaine]
    jouent = set(du_jour["home_team"]) | set(du_jour["away_team"])
    lignes = []
    for _, j in moi.iterrows():
        pid = j["player_id"]
        effectif = effectifs.loc[(pid, semaine)] if (pid, semaine) in effectifs.index else None
        statut_rapport = rapport.get((pid, semaine), "")
        if effectif is None:
            ecarte = "absent de tout effectif NFL"
        elif effectif["status"] in HORS_EFFECTIF:
            ecarte = HORS_EFFECTIF[effectif["status"]]
        elif effectif["team"] not in jouent:
            ecarte = f"bye ({effectif['team']})"
        elif inactifs and effectif["status"] == "INA":
            ecarte = "inactif (annoncé 90 min avant le match)"
        elif statut_rapport in RAPPORT_EXCLUS:
            ecarte = f"rapport de blessures : {statut_rapport}"
        elif pid in taxi:
            ecarte = "taxi squad"
        else:
            ecarte = ""
        lignes.append({"sleeper_id": pid, "nom": j["nom"],
                       "positions": positions_joueur(joueurs_sleeper.get(pid, {"position": j["position"]})),
                       "ecarte": ecarte, "statut_effectif": "" if effectif is None else effectif["status"],
                       "rapport": statut_rapport, "projection": float(projection.get(pid, 0.0)),
                       "points": float(j["points"]), "titulaire_reel": bool(j["titulaire"])})
    d = pd.DataFrame(lignes)
    d["projection"] = d["projection"].fillna(0.0)
    if sleeper is not None:
        d["projection"] = d["sleeper_id"].map(sleeper).fillna(d["projection"])
    return d


def meilleur(cases: list[dict], d: pd.DataFrame, colonne: str) -> pd.Index:
    """Index des titulaires de l'alignement qui maximise `colonne`. À valeur égale, le titulaire réel est gardé."""
    dd = d.assign(projection=d[colonne] + RESTER * d["titulaire_reel"])
    return optimiser(cases, dd).index


def rejouer(poids: float, contexte: dict, inactifs: bool = False, source: str = "sleeper") -> pd.DataFrame:
    """Rejoue chaque semaine. source : « sleeper » (projections Sleeper, maison en secours) ou « maison »."""
    lignes = []
    for semaine in contexte["semaines"]:
        moi, score_adv, rid_adv = semaine_izzi(contexte["points"], semaine, contexte["rid"])
        d = candidats_semaine(moi, semaine, contexte["joues"], contexte["a_priori"], contexte["ids_hebdo"], contexte["joueurs_sleeper"],
                              contexte["effectifs"], contexte["rapport"], contexte["calendrier"],
                              contexte["taxi"], poids, inactifs,
                              contexte["sleeper"][semaine] if source == "sleeper" else None)
        recommandes = meilleur(contexte["cases"], d, "projection")
        reels = d[d["titulaire_reel"]]
        oracle = meilleur(contexte["cases"], d.assign(ecarte=""), "points")  # a posteriori, pour situer
        pts_reco, pts_reel = d.loc[recommandes, "points"].sum(), reels["points"].sum()
        reel_gagne, reco_gagne = pts_reel > score_adv, pts_reco > score_adv
        changes = d.loc[recommandes.difference(reels.index)]
        sortis = reels.loc[reels.index.difference(recommandes)]
        lignes.append({
            "semaine": semaine, "adversaire": rid_adv, "score_adversaire": score_adv,
            "points_reels": pts_reel, "points_recommandes": pts_reco, "gain": pts_reco - pts_reel,
            "maximum_possible": d.loc[oracle, "points"].sum(),
            "projection_reco": d.loc[recommandes, "projection"].sum(),
            "projection_reelle": reels["projection"].sum(),
            "resultat_reel": "V" if reel_gagne else "D", "resultat_reco": "V" if reco_gagne else "D",
            "bilan": ("gagnée" if reco_gagne and not reel_gagne else "perdue" if reel_gagne and not reco_gagne
                      else ""),
            "entrent": ", ".join(f"{n} ({p:.1f})" for n, p in zip(changes["nom"], changes["points"])),
            "sortent": ", ".join(f"{n} ({p:.1f})" for n, p in zip(sortis["nom"], sortis["points"])),
            "reco_sans_jouer": int((d.loc[recommandes, "statut_effectif"] == "INA").sum()),
            "ecartes_res": int((d["statut_effectif"] == "RES").sum()),
        })
    return pd.DataFrame(lignes)


def graphique(b: pd.DataFrame, maison: pd.DataFrame) -> go.Figure:
    """Gain de chaque semaine (barres) et gain cumulé (ligne) du scénario principal (projections Sleeper), gain
    cumulé avec la projection maison en pointillé, victoires gagnées ou perdues annotées."""
    cumul = b["gain"].cumsum()
    fig = go.Figure()
    fig.add_bar(x=b["semaine"], y=b["gain"], name="Gain de la semaine",
                marker_color=np.where(b["gain"] >= 0, "#9fd3b0", "#f2a7a3"))
    fig.add_scatter(x=b["semaine"], y=cumul, mode="lines+markers", name="Gain cumulé (projections Sleeper)",
                    line=dict(color="#2a6fb0", width=3))
    fig.add_scatter(x=maison["semaine"], y=maison["gain"].cumsum(), mode="lines",
                    name="Gain cumulé (projection maison)", line=dict(color="#7f7f7f", width=2, dash="dash"))
    for i, l in b[b["bilan"] != ""].iterrows():
        gagnee = l["bilan"] == "gagnée"
        fig.add_annotation(x=l["semaine"], y=cumul[i], text="victoire gagnée" if gagnee else "victoire perdue",
                           showarrow=True, arrowhead=2, ay=-35, font=dict(color="#1b7a3d" if gagnee else "#b3261e"))
    fig.add_hline(y=0, line_color="#999999", line_width=1)
    fig.update_layout(template="plotly_white", barmode="overlay",
                      title=f"Backtest de l'optimiseur : alignement recommandé − alignement réel d'{MOI}",
                      xaxis=dict(title="Semaine", dtick=1), yaxis_title="Points (vrais points Sleeper)",
                      legend=dict(orientation="h", y=1.02, x=0, yanchor="bottom"))
    return fig


def bilan(b: pd.DataFrame) -> str:
    gagnees, perdues = (b["bilan"] == "gagnée").sum(), (b["bilan"] == "perdue").sum()
    return (f"gain {b['gain'].sum():+.1f} pts ({b['gain'].mean():+.1f} par semaine), bilan "
            f"{(b['resultat_reco'] == 'V').sum()}-{(b['resultat_reco'] == 'D').sum()} au lieu de "
            f"{(b['resultat_reel'] == 'V').sum()}-{(b['resultat_reel'] == 'D').sum()} ({gagnees} victoire(s) "
            f"gagnée(s), {perdues} perdue(s), soit {gagnees - perdues:+d})")


def main():
    points = pd.read_parquet(POINTS_SEMAINES)
    points["player_id"] = points["player_id"].astype(str)
    hebdo = pd.read_csv(WAR_HEBDO)
    joues = hebdo[hebdo["statut"] == "joué"]
    ids_hebdo = (hebdo.dropna(subset=["sleeper_id"]).drop_duplicates("nom")
                 .set_index("nom")["sleeper_id"].astype("int64").astype(str))
    saison = nfl.get_current_season()
    calendrier, effectifs, rapport = contexte_nflverse(saison)
    roster = pd.read_csv(ROSTER_JOUEURS, dtype={"player_id": str})
    rid = roster_id_moi()
    semaines = sorted(s for s in points["semaine"].unique() if s >= 2)
    contexte = {"points": points, "joues": joues, "a_priori": a_priori_saison_precedente(hebdo)[0],
                "ids_hebdo": ids_hebdo, "joueurs_sleeper": charger_joueurs(),
                "effectifs": effectifs, "rapport": rapport, "calendrier": calendrier, "rid": rid,
                "taxi": set(roster.loc[(roster["roster_id"] == rid) & (roster["statut"] == "taxi"), "player_id"]),
                "cases": lire_regles()["cases"], "semaines": semaines}
    regles = bareme()
    contexte["sleeper"] = {t: points_projetes(saison, t, regles=regles) for t in semaines}

    b = rejouer(POIDS_RECENT, contexte, inactifs=True)
    vendredi = rejouer(POIDS_RECENT, contexte, inactifs=False)
    maison = rejouer(POIDS_RECENT, contexte, inactifs=True, source="maison")
    naif = rejouer(0.0, contexte, inactifs=True, source="maison")
    sans_a_priori = rejouer(POIDS_RECENT, {**contexte, "a_priori": None}, inactifs=True, source="maison")

    print(f"Backtest de l'optimiseur d'{MOI}, semaines {semaines[0]} à {semaines[-1]} de {saison} "
          "(semaine 1 sautée : aucune donnée avant elle).\n")
    print("Sources de fuite d'information du futur :")
    print("  1. statuts de blessure Sleeper (ceux d'aujourd'hui) : non utilisés → rapport officiel nflverse de la "
          "semaine (vendredi)")
    print("  2. statut « absent » de war_hebdo (constaté après le match) : jamais utilisé ; inactifs INA (publiés "
          "90 min avant chaque match) : utilisés dans le scénario principal")
    print("  3. projection maison : semaines < t seulement, contrôlé à chaque semaine → aucune fuite")
    print(f"  4. POIDS_RECENT = {POIDS_RECENT} choisi sur toute la saison (projection maison) → fuite faible ; avec la "
          f"moyenne saison seule : gain {naif['gain'].sum():+.1f} pts au lieu de {maison['gain'].sum():+.1f}"
          + (" (mêmes alignements chaque semaine : la fuite est sans effet)"
             if (naif["entrent"] == maison["entrent"]).all() and (naif["sortent"] == maison["sortent"]).all() else ""))
    print(f"  4 bis. A_PRIORI_MATCHS = {A_PRIORI_MATCHS} choisi sur l'erreur de toute la ligue aux mêmes semaines → "
          f"fuite faible ; sans a priori : {bilan(sans_a_priori)}")
    print(f"  5. statut RES des effectifs (instantané de date inconnue) : {b['ecartes_res'].sum()} exclusions "
          "joueur-semaine, dont certaines peuvent être postérieures au match")
    print("  6. taxi squad actuel appliqué à toutes les semaines (approximation) ; 7. positions Sleeper actuelles "
          "(stables)")
    print("  8. projections Sleeper : horodatées ~35 h après le coup d'envoi, mais non recalées sur les résultats "
          "(vérifié, voir projections_sleeper.py) ; elles intègrent déjà les inactifs du jour de match\n")

    print("Scénario principal (projections Sleeper, rapport du vendredi + inactifs du jour de match) :")
    vue = b[["semaine", "score_adversaire", "points_reels", "points_recommandes", "gain", "maximum_possible",
             "resultat_reel", "resultat_reco", "bilan"]]
    print(vue.round(1).to_string(index=False))
    print(f"\nGain total : {bilan(b)}")
    print(f"Semaines meilleures / pires / égales : {(b['gain'] > 0.005).sum()} / {(b['gain'] < -0.005).sum()} / "
          f"{(b['gain'].abs() <= 0.005).sum()}")
    print(f"Projection maison (OPT-01, a priori de la saison précédente) : {bilan(maison)}")
    print(f"Rapport du vendredi seul (inactifs inconnus) : {bilan(vendredi)} ; {vendredi['reco_sans_jouer'].sum()} "
          "titulaires recommandés finalement inactifs")
    print(f"Maximum possible a posteriori : {b['maximum_possible'].sum() - b['points_reels'].sum():+.1f} points "
          "au-dessus de l'alignement réel (avec le futur, pour situer)")
    print(f"Projeté avant les matchs : l'optimiseur promettait "
          f"{(b['projection_reco'] - b['projection_reelle']).sum():+.1f} points sur la saison.\n")
    print("Changements proposés chaque semaine (vrais points entre parenthèses) :")
    for _, l in b[b["entrent"] != ""].iterrows():
        print(f"  S{l['semaine']:>2} {l['gain']:+6.1f}  entrent : {l['entrent']}  |  sortent : {l['sortent']}")

    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    b.round(2).to_csv(SORTIE, index=False, encoding="utf-8")
    GRAPHIQUE.parent.mkdir(exist_ok=True)
    graphique(b, maison).write_image(GRAPHIQUE, width=1100, height=550, scale=2)
    print(f"\n→ {SORTIE}\n→ {GRAPHIQUE}")


if __name__ == "__main__":
    main()
