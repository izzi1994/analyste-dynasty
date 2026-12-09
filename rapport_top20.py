"""Crée une page HTML lisible du top 20 de la valeur dynasty de la ligue (US-11).

Lit data/processed/top20_ligue.csv (produit par valeur_dynasty.ipynb) et écrit
rapports/top20_ligue.html : une page autonome, à ouvrir d'un double-clic dans le navigateur.

Utilisation :
    python rapport_top20.py
    open rapports/top20_ligue.html
"""

from datetime import date
from html import escape
from pathlib import Path

import pandas as pd

RACINE = Path(__file__).parent
SOURCE = RACINE / "data" / "processed" / "top20_ligue.csv"
SORTIE = RACINE / "rapports" / "top20_ligue.html"
MOI = "izzi"

COULEUR_POSITION = {"QB": "#257de0", "RB": "#f47230", "WR": "#00a888", "TE": "#d28e05"}
STATUTS = {"titulaire": "Titulaire", "banc": "Banc", "ir": "IR", "taxi": "Taxi"}

STYLE = """
:root { color-scheme: light; --fond: #ffffff; --carte: #f7f7f7; --texte: #191919; --texte-2: #666666;
        --ligne: #e6e6e6; --barre: #b4b4b4; --moi: #257de0; --moi-fond: #e6f0fc; }
@media (prefers-color-scheme: dark) {
  :root { color-scheme: dark; --fond: #191919; --carte: #222222; --texte: #efefef; --texte-2: #9c9c9c;
          --ligne: #333333; --barre: #5a5a5a; --moi: #338ced; --moi-fond: #1b2a3d; }
}
* { box-sizing: border-box; }
body { margin: 0; background: var(--fond); color: var(--texte);
       font: 15px/1.45 Inter, -apple-system, "Segoe UI", Helvetica, Arial, sans-serif; }
main { max-width: 1100px; margin: 0 auto; padding: 32px 20px 48px; }
h1 { font-size: 26px; margin: 0 0 4px; }
.sous-titre { color: var(--texte-2); margin: 0 0 24px; }
.resume { display: flex; flex-wrap: wrap; gap: 12px; margin-bottom: 24px; }
.tuile { background: var(--carte); border-radius: 10px; padding: 12px 16px; min-width: 150px; }
.tuile b { display: block; font-size: 22px; }
.tuile span { color: var(--texte-2); font-size: 13px; }
table { width: 100%; border-collapse: collapse; }
th { text-align: left; font-size: 12px; text-transform: uppercase; letter-spacing: .04em;
     color: var(--texte-2); font-weight: 600; padding: 8px 10px; border-bottom: 1px solid var(--ligne); }
td { padding: 9px 10px; border-bottom: 1px solid var(--ligne); vertical-align: middle; }
td.num, th.num { text-align: right; font-variant-numeric: tabular-nums; }
tr.moi td { background: var(--moi-fond); font-weight: 600; }
.rang { color: var(--texte-2); width: 36px; }
.nom small { display: block; color: var(--texte-2); font-weight: 400; font-size: 12px; }
.pos { display: inline-block; min-width: 34px; text-align: center; padding: 2px 6px; border-radius: 6px;
       color: #fff; font-size: 12px; font-weight: 700; }
.valeur { width: 260px; }
.barre { display: flex; align-items: center; gap: 8px; }
.barre div { height: 10px; border-radius: 0 5px 5px 0; background: var(--barre); }
tr.moi .barre div { background: var(--moi); }
.barre span { font-weight: 700; font-variant-numeric: tabular-nums; min-width: 34px; }
.note { color: var(--texte-2); font-size: 13px; margin-top: 20px; }
@media (max-width: 760px) { .cache-mobile { display: none; } .valeur { width: 140px; } }
"""


def nombre(x, fmt):
    """Nombre formaté, ou tiret s'il manque (rookie sans projection, joueur absent du marché)."""
    return "—" if pd.isna(x) else fmt.format(x)


def ligne(j, maxi):
    """Une ligne du tableau pour un joueur."""
    moi = j["equipe_fantasy"].endswith(f"({MOI})")
    largeur = 100 * j["valeur"] / maxi
    pos = escape(j["position"])
    return f"""
    <tr class="{'moi' if moi else ''}">
      <td class="rang num">{int(j['rang'])}</td>
      <td class="nom">{escape(j['nom'])}<small>{escape(str(j['equipe_nfl']))} · {j['age']:.1f} ans</small></td>
      <td><span class="pos" style="background:{COULEUR_POSITION.get(j['position'], '#666')}">{pos}</span></td>
      <td>{escape(j['equipe_fantasy'])}<small style="display:block;color:var(--texte-2)">{STATUTS.get(j['statut'], j['statut'])}</small></td>
      <td class="num cache-mobile">{nombre(j['ppm_projete_2027'], '{:.1f}')}</td>
      <td class="num cache-mobile">{nombre(j['rang_modele'], '{:.0f}')}</td>
      <td class="num cache-mobile">{nombre(j['rang_marche'], '{:.0f}')}</td>
      <td class="valeur"><div class="barre"><div style="width:{largeur:.0f}%"></div><span>{j['valeur']:.0f}</span></div></td>
    </tr>"""


def main():
    top = pd.read_csv(SOURCE, dtype={"player_id": str})
    maxi = top["valeur"].max()
    nb_izzi = top["equipe_fantasy"].str.endswith(f"({MOI})").sum()
    par_position = " · ".join(f"{n} {p}" for p, n in top["position"].value_counts().items())
    alpha = top["alpha"].iloc[0]
    mise_a_jour = date.fromtimestamp(SOURCE.stat().st_mtime).strftime("%d/%m/%Y")

    page = f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Top 20 de la valeur dynasty</title>
<style>{STYLE}</style>
</head>
<body>
<main>
  <h1>Top 20 de la valeur dynasty de la ligue</h1>
  <p class="sous-titre">{alpha:.0%} notre modèle + {1 - alpha:.0%} consensus du marché (FantasyPros) ·
     données du {mise_a_jour} · joueurs d'{MOI} surlignés</p>
  <div class="resume">
    <div class="tuile"><b>{escape(top.iloc[0]['nom'])}</b><span>n° 1 · valeur {top.iloc[0]['valeur']:.0f}</span></div>
    <div class="tuile"><b>{nb_izzi} / 20</b><span>joueurs de Twin Towers ({MOI})</span></div>
    <div class="tuile"><b>{top['age'].median():.1f} ans</b><span>âge médian du top 20</span></div>
    <div class="tuile"><b style="font-size:16px">{par_position}</b><span>répartition par position</span></div>
  </div>
  <table>
    <thead><tr>
      <th class="num">#</th><th>Joueur</th><th>Pos.</th><th>Équipe fantasy</th>
      <th class="num cache-mobile">Pts/match 2027</th><th class="num cache-mobile">Rang modèle</th>
      <th class="num cache-mobile">Rang marché</th><th>Valeur dynasty</th>
    </tr></thead>
    <tbody>{''.join(ligne(j, maxi) for _, j in top.iterrows())}
    </tbody>
  </table>
  <p class="note"><b>Comment lire :</b> valeur = ALPHA × valeur modèle + (1 − ALPHA) × valeur marché, avec ALPHA =
  {alpha:g}. <b>Valeur modèle</b> = rareté (points par match projetés en 2027 au-dessus du remplaçant de la position)
  × 17 matchs × années productives pondérées (déclin progressif avec l'âge, chaque année compte 85 % de la
  précédente). <b>Valeur marché</b> = la valeur modèle qui correspond au rang du joueur dans le consensus dynasty
  Superflex de FantasyPros. Les rangs sont calculés parmi les joueurs des rosters de la ligue. Calcul détaillé dans
  <code>valeur_dynasty.ipynb</code>.</p>
</main>
</body>
</html>
"""
    SORTIE.parent.mkdir(exist_ok=True)
    SORTIE.write_text(page, encoding="utf-8")
    print(f"Page enregistrée : {SORTIE}")


if __name__ == "__main__":
    main()
