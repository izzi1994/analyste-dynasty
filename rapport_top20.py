"""Crée une page HTML lisible du top 20 de la valeur dynasty de la ligue (US-11).

Lit data/processed/valeur_ligue.csv (tous les joueurs des rosters, produit par valeur_dynasty.ipynb) et écrit
rapports/top20_ligue.html : une page autonome, à ouvrir d'un double-clic dans le navigateur.
Un curseur fait varier le poids de notre modèle face au consensus du marché ; le top 20 se recalcule
dans la page avec valeur = alpha × valeur modèle + (1 − alpha) × valeur marché.

Utilisation :
    python rapport_top20.py
    open rapports/top20_ligue.html
"""

from datetime import date
import json
from pathlib import Path

import pandas as pd

RACINE = Path(__file__).parent
SOURCE = RACINE / "data" / "processed" / "valeur_ligue.csv"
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
.curseur { background: var(--carte); border-radius: 10px; padding: 14px 18px; margin-bottom: 20px; }
.curseur label { display: flex; justify-content: space-between; font-size: 13px; color: var(--texte-2); }
.curseur input { width: 100%; accent-color: var(--moi); margin: 8px 0 4px; }
.curseur output { font-weight: 700; color: var(--texte); }
.mvt { font-size: 12px; color: var(--texte-2); }
.note { color: var(--texte-2); font-size: 13px; margin-top: 20px; }
@media (max-width: 760px) { .cache-mobile { display: none; } .valeur { width: 140px; } }
"""


COLONNES = ["player_id", "nom", "position", "equipe_nfl", "equipe_fantasy", "statut", "age",
            "ppm_projete_2027", "rang_modele", "rang_marche", "valeur_modele", "valeur_marche"]

SCRIPT = """
const JOUEURS = __JOUEURS__;
const COULEURS = __COULEURS__, STATUTS = __STATUTS__, MOI = __MOI__, ALPHA_NOTEBOOK = __ALPHA__;
const echapper = t => String(t ?? "").replace(/[&<>"']/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[c]));
const nombre = (x, d) => x === null || x === undefined ? "—" : x.toFixed(d);

function valeur(j, a) {
  if (j.valeur_modele === null) return j.valeur_marche;
  if (j.valeur_marche === null) return j.valeur_modele;
  return a * j.valeur_modele + (1 - a) * j.valeur_marche;
}

function classement(a) {
  return JOUEURS.map(j => ({...j, valeur: valeur(j, a)})).filter(j => j.valeur !== null)
                .sort((x, y) => y.valeur - x.valeur);
}

function afficher() {
  const a = Number(document.getElementById("alpha").value) / 100;
  document.getElementById("poids").textContent =
    `${Math.round(a * 100)} % notre modèle · ${Math.round((1 - a) * 100)} % marché`;
  const reference = new Map(classement(ALPHA_NOTEBOOK).map((j, i) => [j.player_id, i + 1]));
  const top = classement(a).slice(0, 20);
  const maxi = top[0].valeur;
  document.getElementById("lignes").innerHTML = top.map((j, i) => {
    const moi = j.equipe_fantasy.endsWith(`(${MOI})`);
    const avant = reference.get(j.player_id), ecart = avant - (i + 1);
    const mvt = a === ALPHA_NOTEBOOK ? "" : ecart > 0 ? `▲ ${ecart}` : ecart < 0 ? `▼ ${-ecart}` : "=";
    return `<tr class="${moi ? "moi" : ""}">
      <td class="rang num">${i + 1}<span class="mvt" style="display:block">${mvt}</span></td>
      <td class="nom">${echapper(j.nom)}<small>${echapper(j.equipe_nfl)} · ${j.age.toFixed(1)} ans</small></td>
      <td><span class="pos" style="background:${COULEURS[j.position] || "#666"}">${echapper(j.position)}</span></td>
      <td>${echapper(j.equipe_fantasy)}<small style="display:block;color:var(--texte-2)">${echapper(STATUTS[j.statut] || j.statut)}</small></td>
      <td class="num cache-mobile">${nombre(j.ppm_projete_2027, 1)}</td>
      <td class="num cache-mobile">${nombre(j.rang_modele, 0)}</td>
      <td class="num cache-mobile">${nombre(j.rang_marche, 0)}</td>
      <td class="valeur"><div class="barre"><div style="width:${(100 * j.valeur / maxi).toFixed(0)}%"></div><span>${j.valeur.toFixed(0)}</span></div></td>
    </tr>`;
  }).join("");
  const ages = top.map(j => j.age).sort((x, y) => x - y);
  const positions = {};
  top.forEach(j => positions[j.position] = (positions[j.position] || 0) + 1);
  document.getElementById("t-premier").textContent = top[0].nom;
  document.getElementById("t-premier-valeur").textContent = `n° 1 · valeur ${top[0].valeur.toFixed(0)}`;
  document.getElementById("t-izzi").textContent = `${top.filter(j => j.equipe_fantasy.endsWith(`(${MOI})`)).length} / 20`;
  document.getElementById("t-age").textContent = `${((ages[9] + ages[10]) / 2).toFixed(1)} ans`;
  document.getElementById("t-positions").textContent =
    Object.entries(positions).sort((x, y) => y[1] - x[1]).map(([p, n]) => `${n} ${p}`).join(" · ");
}

document.getElementById("alpha").addEventListener("input", afficher);
document.getElementById("reinitialiser").addEventListener("click", () => {
  document.getElementById("alpha").value = Math.round(ALPHA_NOTEBOOK * 100); afficher();
});
afficher();
"""


def main():
    ligue = pd.read_csv(SOURCE, dtype={"player_id": str})
    alpha = float(ligue["alpha"].iloc[0])
    joueurs = json.loads(ligue[COLONNES].to_json(orient="records"))   # NaN -> null
    mise_a_jour = date.fromtimestamp(SOURCE.stat().st_mtime).strftime("%d/%m/%Y")
    script = (SCRIPT.replace("__JOUEURS__", json.dumps(joueurs, ensure_ascii=False).replace("</", "<\\/"))
              .replace("__COULEURS__", json.dumps(COULEUR_POSITION)).replace("__STATUTS__", json.dumps(STATUTS))
              .replace("__MOI__", json.dumps(MOI)).replace("__ALPHA__", json.dumps(alpha)))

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
  <p class="sous-titre">Notre modèle et le consensus du marché (FantasyPros, dynasty Superflex) ·
     données du {mise_a_jour} · joueurs d'{MOI} surlignés</p>
  <div class="curseur">
    <label><span>← Marché seul</span><output id="poids"></output><span>Notre modèle seul →</span></label>
    <input id="alpha" type="range" min="0" max="100" step="5" value="{round(alpha * 100)}"
           aria-label="Poids de notre modèle face au marché">
    <label><span>Les ▲ ▼ comparent au classement du notebook (ALPHA = {alpha:g}).</span>
      <button id="reinitialiser" type="button">Revenir à {alpha:g}</button></label>
  </div>
  <div class="resume">
    <div class="tuile"><b id="t-premier"></b><span id="t-premier-valeur"></span></div>
    <div class="tuile"><b id="t-izzi"></b><span>joueurs de Twin Towers ({MOI})</span></div>
    <div class="tuile"><b id="t-age"></b><span>âge médian du top 20</span></div>
    <div class="tuile"><b id="t-positions" style="font-size:16px"></b><span>répartition par position</span></div>
  </div>
  <table>
    <thead><tr>
      <th class="num">#</th><th>Joueur</th><th>Pos.</th><th>Équipe fantasy</th>
      <th class="num cache-mobile">Pts/match 2027</th><th class="num cache-mobile">Rang modèle</th>
      <th class="num cache-mobile">Rang marché</th><th>Valeur dynasty</th>
    </tr></thead>
    <tbody id="lignes"></tbody>
  </table>
  <p class="note"><b>Comment lire :</b> valeur = alpha × valeur modèle + (1 − alpha) × valeur marché, alpha étant
  réglé par le curseur. <b>Valeur modèle</b> = rareté (points par match projetés en 2027 au-dessus du remplaçant de
  la position) × 17 matchs × années productives pondérées (déclin progressif avec l'âge, chaque année compte 85 %
  de la précédente). <b>Valeur marché</b> = la valeur modèle qui correspond au rang du joueur dans le consensus.
  Un joueur sans projection (rookie) prend sa valeur marché, un joueur absent du consensus sa valeur modèle.
  Les rangs sont calculés parmi les {len(ligue)} joueurs des rosters. Calcul détaillé dans
  <code>valeur_dynasty.ipynb</code>.</p>
</main>
<script>{script}</script>
</body>
</html>
"""
    SORTIE.parent.mkdir(exist_ok=True)
    SORTIE.write_text(page, encoding="utf-8")
    print(f"Page enregistrée : {SORTIE} ({len(joueurs)} joueurs, curseur à {alpha:g})")


if __name__ == "__main__":
    main()
