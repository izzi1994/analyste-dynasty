"""Points de référence par semaine et par position : titulaire moyen et joueur de remplacement (WAR-02).

Utilisation :
    python war_references.py
    → data/processed/references_semaines.csv  (semaine, position, pts_titulaire_moyen, pts_remplacement)

Le WAR d'un joueur comparera ses points à ces deux références : le titulaire moyen situe l'équipe « moyenne » de
la semaine, le remplaçant ce qu'on obtiendrait gratuitement à sa place.

1. Titulaire moyen : les vrais titulaires alignés par les gérants, lus dans les matchups Sleeper (starters et
   starters_points, dans l'ordre des cases de la ligue).
   - QB, RB, WR, TE : tous les titulaires de la position, quelle que soit leur case (FLEX et SUPER_FLEX compris).
   - FLEX : les joueurs alignés dans les cases FLEX et WRRB_FLEX. La SUPER_FLEX, occupée à 80 % par des QB, n'en
     fait pas partie.

2. Remplaçant : même rang qu'à US-11 (valeur_dynasty.ipynb, étape 3).
   - N titulaires d'une position = 12 × cases réservées + nombre moyen de joueurs de la position dans les cases
     flexibles ; le remplaçant est au rang N + 1.
   - Chaque semaine, tous les joueurs NFL de la position qui ont joué (stats nflverse, barème de la ligue) sont
     classés par leurs points ; le remplaçant est le premier joueur classé au rang N + 1 ou au-delà qui n'était
     titulaire dans aucune équipe de la ligue (joueur sur un banc ou agent libre).
   - FLEX : le meilleur des remplaçants RB, WR et TE de la semaine (ce qu'on mettrait dans la case à sa place).

Joueurs des deux côtés du ballon (Travis Hunter : DB pour Sleeper, CB pour nflverse, mais aussi WR) : on prend
leur position offensive dans fantasy_positions de Sleeper, pour les titulaires comme pour la recherche du remplaçant.

Semaines retenues : celles jouées dans la ligue (même règle que war_distributions.py) et présentes dans nflverse.
"""

from pathlib import Path

import nflreadpy as nfl
import pandas as pd

from collecte import API, get_json, league_id
from contexte import Chemin
from equipe import charger_joueurs
from historique import POSITIONS, bareme_ligue, points_par_match, table_identifiants
from war_distributions import scores_equipes

SORTIE = Chemin("processed/references_semaines.csv")
CASES_FLEX = ["FLEX", "WRRB_FLEX", "SUPER_FLEX"]   # cases flexibles (comptées dans N, comme à US-11)
CASES_LIGNE_FLEX = ["FLEX", "WRRB_FLEX"]           # cases de la ligne FLEX du fichier
POSITIONS_LIGNE_FLEX = ["RB", "WR", "TE"]


def position_offensive(joueur):
    """Position Sleeper ; pour un joueur des deux côtés du ballon, sa position offensive (fantasy_positions)."""
    if joueur.get("position") in POSITIONS:
        return joueur["position"]
    return next((p for p in joueur.get("fantasy_positions") or [] if p in POSITIONS), joueur.get("position"))


def stats_semaine(saison, joueurs_sleeper):
    """Stats nflverse match par match de la saison, points au barème de la ligue, position offensive Sleeper."""
    stats = nfl.load_player_stats([saison], summary_level="week").to_pandas()
    stats = stats[stats["season_type"] == "REG"].copy()
    stats["points"] = points_par_match(stats, bareme_ligue())
    stats["sleeper_id"] = stats["player_id"].map(table_identifiants(joueurs_sleeper))
    position_sleeper = stats["sleeper_id"].map(lambda pid: position_offensive(joueurs_sleeper.get(pid, {})))
    stats["position"] = position_sleeper.where(position_sleeper.isin(POSITIONS), stats["position"])
    return stats[stats["position"].isin(POSITIONS)]


def titulaires_alignes(semaines, cases, joueurs_sleeper):
    """Une ligne par titulaire aligné : semaine, équipe, case, joueur, position, points (Sleeper)."""
    lignes = []
    for semaine in semaines:
        for equipe in get_json(f"{API}/league/{league_id()}/matchups/{semaine}"):
            for case, pid, pts in zip(cases, equipe.get("starters") or [], equipe.get("starters_points") or []):
                if pid == "0":  # case laissée vide : 0 point, mais aucun joueur à compter
                    continue
                lignes.append({"semaine": semaine, "roster_id": equipe["roster_id"], "case": case,
                               "player_id": pid, "position": position_offensive(joueurs_sleeper.get(pid, {})),
                               "points": pts})
    return pd.DataFrame(lignes)


def rangs_remplacement(titulaires, cases, nb_equipes):
    """Rang du remplaçant par position, calculé comme à US-11 : N titulaires + 1."""
    semaines = titulaires["semaine"].nunique()
    reservees = pd.Series(cases).value_counts().reindex(POSITIONS, fill_value=0) * nb_equipes
    en_flex = (titulaires[titulaires["case"].isin(CASES_FLEX)].groupby("position").size()
               .reindex(POSITIONS, fill_value=0) / semaines)
    return (reservees + en_flex).round().astype(int) + 1


def remplacants(stats, titulaires, rangs):
    """Points du remplaçant de chaque (semaine, position) parmi tous les joueurs NFL de la semaine."""
    deja_titulaires = set(zip(titulaires["semaine"], titulaires["player_id"]))
    lignes = []
    for (semaine, pos), d in stats.groupby(["week", "position"]):
        d = d.sort_values("points", ascending=False).reset_index(drop=True)
        d["rang"] = d.index + 1
        libres = d[(d["rang"] >= rangs[pos])
                   & ~pd.Series(list(zip(d["week"], d["sleeper_id"])), index=d.index).isin(deja_titulaires)]
        j = libres.iloc[0]
        lignes.append({"semaine": semaine, "position": pos, "pts_remplacement": j["points"],
                       "remplacant": j["player_display_name"], "rang_remplacant": j["rang"]})
    return pd.DataFrame(lignes)


def references(titulaires, rempl):
    moyenne_pos = (titulaires[titulaires["position"].isin(POSITIONS)]
                   .groupby(["semaine", "position"])["points"].mean().rename("pts_titulaire_moyen").reset_index())
    moyenne_flex = (titulaires[titulaires["case"].isin(CASES_LIGNE_FLEX)].groupby("semaine")["points"].mean()
                    .rename("pts_titulaire_moyen").reset_index().assign(position="FLEX"))
    rempl_flex = (rempl[rempl["position"].isin(POSITIONS_LIGNE_FLEX)]
                  .sort_values("pts_remplacement").groupby("semaine").tail(1).assign(position="FLEX"))
    ref = pd.concat([moyenne_pos, moyenne_flex]).merge(pd.concat([rempl, rempl_flex]), on=["semaine", "position"])
    ordre = {p: i for i, p in enumerate(POSITIONS + ["FLEX"])}
    return ref.sort_values(["semaine", "position"], key=lambda c: c.map(ordre) if c.name == "position" else c)


def main():
    reglages = get_json(f"{API}/league/{league_id()}")
    cases = [c for c in reglages["roster_positions"] if c != "BN"]
    joueurs_sleeper = charger_joueurs()

    stats = stats_semaine(nfl.get_current_season(), joueurs_sleeper)
    semaines = sorted(set(scores_equipes()["semaine"]) & set(stats["week"]))
    stats = stats[stats["week"].isin(semaines)]

    titulaires = titulaires_alignes(semaines, cases, joueurs_sleeper)
    rangs = rangs_remplacement(titulaires, cases, reglages["total_rosters"])
    print("Rang du remplaçant (US-11) :", ", ".join(f"{p} {r}ᵉ" for p, r in rangs.items()))

    ref = references(titulaires, remplacants(stats, titulaires, rangs))
    SORTIE.parent.mkdir(parents=True, exist_ok=True)
    (ref[["semaine", "position", "pts_titulaire_moyen", "pts_remplacement"]].round(2)
     .to_csv(SORTIE, index=False, encoding="utf-8"))

    ref["ecart"] = ref["pts_titulaire_moyen"] - ref["pts_remplacement"]
    resume = (ref.groupby("position", sort=False)
              .agg(titulaire_moyen=("pts_titulaire_moyen", "mean"), remplacant=("pts_remplacement", "mean"),
                   ecart=("ecart", "mean"), ecart_min=("ecart", "min"), ecart_max=("ecart", "max"))
              .round(1))
    print(f"\nMoyenne sur {len(semaines)} semaines (points par semaine) :\n{resume.to_string()}")
    print(f"\n→ {SORTIE}")
    return ref


if __name__ == "__main__":
    main()
