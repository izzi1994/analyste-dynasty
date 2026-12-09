"""Génère dashboard/echange.html : le calculateur d'échange d'US-17 en page HTML autonome (US-19).

Utilisation :
    python calculateur_echange.py      # → dashboard/echange.html (double-clic pour l'ouvrir)

La page contient les données de la ligue (joueurs des rosters avec leur valeur US-11, choix de repêchage US-13,
statut d'izzi, cases de l'alignement) et refait en JavaScript exactement les calculs d'analyse_echange.py, avec
les mêmes réglages : statut, consolidation, alignement, verdict, 3 raisons et contre-offre. Aucun serveur n'est
nécessaire ; la page est lisible sur téléphone.

Le dossier dashboard/ n'est pas versionné : la page contient les données de la ligue.
"""

import html
import json
from datetime import date
from pathlib import Path

import pandas as pd

import analyse_echange as ae
from rapport import MOI

SORTIE = Path("dashboard/echange.html")

# Cœur du calcul, en JavaScript : même logique et mêmes textes qu'analyse_echange.py.
# Séparé de l'interface pour pouvoir être testé avec Node (tests/test_calculateur_echange.py).
LOGIQUE = r"""
const ELIG = {QB: ["QB"], RB: ["RB"], WR: ["WR"], TE: ["TE"], WRRB_FLEX: ["RB", "WR"],
              FLEX: ["RB", "WR", "TE"], SUPER_FLEX: ["QB", "RB", "WR", "TE"]};
const R = DATA.reglages;
const ACTIFS = Object.fromEntries([...DATA.joueurs, ...DATA.choix].map(a => [a.id, a]));

function fr(x, d = 1) {
  const s = Math.abs(x).toFixed(d).split(".");
  const ent = s[0].replace(/\B(?=(\d{3})+(?!\d))/g, " ");
  return (x < 0 && Number(Math.abs(x).toFixed(d)) !== 0 ? "-" : "") + ent + (d ? "," + s[1] : "");
}
function signe(x, d = 0) { return (x >= 0 ? "+" : "−") + fr(Math.abs(x), d); }
function pct(p) { return Math.round(p * 100) + "%"; }

function meilleurAlignement(joueurs) {
  const ordre = [...DATA.cases].sort((a, b) => (ELIG[a] || []).length - (ELIG[b] || []).length);
  const dispo = joueurs.filter(j => j.ppm !== null).sort((a, b) => b.ppm - a.ppm);
  const pris = new Set();
  return ordre.map(c => {
    const j = dispo.find(x => (ELIG[c] || []).includes(x.position) && !pris.has(x.id));
    if (!j) return [c, "—", "", 0];
    pris.add(j.id);
    return [c, j.nom, j.position, j.ppm];
  });
}

function valeurStatut(a, statut) {
  const [imm, fut, pc] = R.poids_statut[statut];
  if (a.genre === "choix") return a.valeur * pc;
  return a.valeur * (a.part * imm + (1 - a.part) * fut);
}

function consolider(vals) {
  const tries = [...vals].sort((a, b) => b - a);
  return tries.reduce((s, v, i) => s + v * R.consolidation[Math.min(i, R.consolidation.length - 1)], 0);
}

function analyser(donne, recoit) {
  const statut = DATA.moi.statut;
  const partenaire = recoit[0].equipe;
  const roster = DATA.joueurs.filter(j => j.equipe === DATA.moi.equipe);
  const idsDonnes = new Set(donne.filter(a => a.genre === "joueur").map(a => a.id));
  const recus = recoit.filter(a => a.genre === "joueur");
  const apres = [...roster.filter(j => !idsDonnes.has(j.id)), ...recus];
  const avantAl = meilleurAlignement(roster), apresAl = meilleurAlignement(apres);
  const total = al => al.reduce((s, x) => s + x[3], 0);
  const deltaSemaine = total(apresAl) - total(avantAl);
  const effetAlignement = deltaSemaine * R.matchs_saison * R.poids_alignement[statut];

  const cote = {};
  for (const [nom, actifs] of [["donne", donne], ["recoit", recoit]]) {
    const ajustees = actifs.map(a => valeurStatut(a, statut));
    cote[nom] = {base: actifs.reduce((s, a) => s + a.valeur, 0), statut: ajustees.reduce((s, v) => s + v, 0),
                 consolide: consolider(ajustees)};
  }
  const G = cote.donne.consolide + Math.max(0, -effetAlignement);
  const Rv = cote.recoit.consolide + Math.max(0, effetAlignement);
  const r = G ? Rv / G : Infinity;
  const effets = {
    base: cote.recoit.base - cote.donne.base,
    statut: (cote.recoit.statut - cote.recoit.base) - (cote.donne.statut - cote.donne.base),
    consolidation: (cote.recoit.consolide - cote.recoit.statut) - (cote.donne.consolide - cote.donne.statut),
    alignement: effetAlignement,
  };
  let verdict = r >= R.seuil_accepter ? "ACCEPTER" : r >= R.seuil_refuser ? "CONTRE-OFFRE" : "REFUSER";
  const gardeFou = statut.startsWith("contender") && deltaSemaine < R.garde_fou && verdict === "ACCEPTER";
  if (gardeFou) verdict = "CONTRE-OFFRE";
  return {statut, partenaire, donne, recoit, cote, G, R: Rv, r, effets, deltaSemaine, avantAl, apresAl, verdict,
          gardeFou};
}

function contreOffre(res) {
  const deja = new Set(res.recoit.map(a => a.id));
  const candidats = [...DATA.joueurs.filter(j => j.equipe === res.partenaire && j.valeur > 0),
                     ...DATA.choix.filter(c => c.equipe === res.partenaire)];
  let meilleur = null;
  for (const c of candidats) {
    if (deja.has(c.id)) continue;
    const essai = analyser(res.donne, [...res.recoit, c]);
    if (essai.r >= R.seuil_accepter && !essai.gardeFou && (!meilleur || c.valeur < meilleur[0].valeur))
      meilleur = [c, essai];
  }
  return meilleur;
}

function raisons(res) {
  const eff = res.effets, s = res.statut;
  const [imm, fut, pc] = R.poids_statut[s];
  const d = res.cote.donne, rc = res.cote.recoit;
  const t = {};
  t.base = `Valeur dynasty US-11 : izzi reçoit ${fr(rc.base)} et donne ${fr(d.base)} (${signe(eff.base)}).`;
  const tous = [...res.recoit, ...res.donne];
  const detail = tous.filter(a => a.genre === "joueur").map(a => `${a.nom} ${pct(a.part)}`).join(", ");
  const nbChoix = tous.filter(a => a.genre === "choix").length;
  t.statut = `Statut « ${s} » : la saison qui vient compte ×${fr(imm, 2)}, les suivantes ×${fr(fut, 2)}`
    + (nbChoix ? `, les choix ×${fr(pc, 2)}` : "")
    + ` (${signe(eff.statut)}). Part de la valeur dans la saison qui vient : ${detail}.`;
  t.consolidation = `Consolidation : ${res.donne.length} actif(s) donné(s) contre ${res.recoit.length} reçu(s) ; `
    + `les actifs secondaires d'un côté sont décotés (${signe(eff.consolidation)}). `
    + (eff.consolidation > 0 ? "Le meilleur actif est du côté d'izzi." :
       eff.consolidation < 0 ? "Le meilleur actif part chez le partenaire." : "");
  const avant = Object.fromEntries(res.avantAl.map(x => [x[1], x]));
  const apres = Object.fromEntries(res.apresAl.map(x => [x[1], x]));
  const entrent = Object.keys(apres).filter(n => !(n in avant) && n !== "—").map(n => `${n} (${apres[n][2]}, ${fr(apres[n][3])})`);
  const sortent = Object.keys(avant).filter(n => !(n in apres) && n !== "—").map(n => `${n} (${avant[n][2]}, ${fr(avant[n][3])})`);
  t.alignement = `Alignement de départ : ${signe(res.deltaSemaine, 1)} pts par semaine, soit `
    + `${signe(res.deltaSemaine * R.matchs_saison)} pts sur une saison (pondéré ${signe(eff.alignement)}). `
    + `Entrent parmi les titulaires : ${entrent.join(", ") || "personne"} ; sortent : ${sortent.join(", ") || "personne"}.`;
  return Object.keys(eff).sort((a, b) => Math.abs(eff[b]) - Math.abs(eff[a])).slice(0, 3).map(k => t[k]);
}
"""

INTERFACE = r"""
const etat = {partenaire: null, donne: new Set(), recoit: new Set()};
const $ = id => document.getElementById(id);
const esc = s => String(s).replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));

function actifsDe(equipe) {
  return [...DATA.joueurs.filter(j => j.equipe === equipe).sort((a, b) => b.valeur - a.valeur),
          ...DATA.choix.filter(c => c.equipe === equipe)];
}
function etiquette(a) {
  if (a.genre === "choix") return `<b>${esc(a.nom)}</b><span>choix · valeur ${fr(a.valeur)}</span>`;
  const age = a.age === null ? "âge ?" : `${fr(a.age)} ans`;
  return `<b>${esc(a.nom)}</b><span>${a.position} · ${age} · valeur ${fr(a.valeur)}`
       + (a.ppm === null ? "" : ` · ${fr(a.ppm)} pts/m`) + `</span>`;
}
function liste(conteneur, equipe, choisis) {
  const filtre = (conteneur === "liste-donne" ? $("filtre-donne") : $("filtre-recoit")).value.toLowerCase();
  $(conteneur).innerHTML = actifsDe(equipe)
    .filter(a => !filtre || a.nom.toLowerCase().includes(filtre) || choisis.has(a.id))
    .map(a => `<label class="actif${choisis.has(a.id) ? " coche" : ""}"><input type="checkbox" data-id="${a.id}"`
      + `${choisis.has(a.id) ? " checked" : ""}>${etiquette(a)}</label>`).join("");
  $(conteneur).querySelectorAll("input").forEach(i => i.addEventListener("change", () => {
    i.checked ? choisis.add(i.dataset.id) : choisis.delete(i.dataset.id);
    rendre();
  }));
}

function rendre() {
  liste("liste-donne", DATA.moi.equipe, etat.donne);
  liste("liste-recoit", etat.partenaire, etat.recoit);
  const donne = [...etat.donne].map(id => ACTIFS[id]), recoit = [...etat.recoit].map(id => ACTIFS[id]);
  if (!donne.length || !recoit.length) {
    $("resultat").innerHTML = `<p class="vide">Coche au moins un actif de chaque côté pour voir le verdict.</p>`;
    return;
  }
  const res = analyser(donne, recoit);
  const lignes = [["1. Valeur dynasty US-11", "base", "base"], ["2. Ajustée selon le statut", "statut", "statut"],
                  ["3. Après consolidation", "consolide", "consolide"]];
  const al = res.effets.alignement;
  let h = `<div class="verdict ${res.verdict === "ACCEPTER" ? "ok" : res.verdict === "REFUSER" ? "non" : "moyen"}">`
    + `<span class="icone">${res.verdict === "ACCEPTER" ? "✓" : res.verdict === "REFUSER" ? "✕" : "↔"}</span>`
    + `<div><b>${res.verdict}</b><span>Rapport reçu / donné : ${fr(res.r, 2)} `
    + `(accepter ≥ ${fr(R.seuil_accepter, 2)}, refuser &lt; ${fr(R.seuil_refuser, 2)})</span></div></div>`;
  if (res.gardeFou)
    h += `<p class="note">Garde-fou : l'alignement perd ${fr(-res.deltaSemaine)} pts par semaine, plus que `
       + `${fr(-R.garde_fou)} pour un contender.</p>`;
  h += `<div class="defile"><table><tr><th></th><th>izzi donne</th><th>izzi reçoit</th></tr>`
    + lignes.map(([t, k]) => `<tr><td>${t}</td><td>${fr(res.cote.donne[k])}</td><td>${fr(res.cote.recoit[k])}</td></tr>`).join("")
    + `<tr><td>4. Impact sur l'alignement</td><td>${fr(Math.max(0, -al))}</td><td>${fr(Math.max(0, al))}</td></tr>`
    + `<tr class="total"><td>Total ajusté</td><td>${fr(res.G)}</td><td>${fr(res.R)}</td></tr></table></div>`;
  h += `<h3>Les 3 raisons principales</h3><ol>${raisons(res).map(t => `<li>${esc(t)}</li>`).join("")}</ol>`;
  if (res.verdict === "CONTRE-OFFRE") {
    const c = contreOffre(res);
    h += c ? `<p class="contre">Contre-offre : demander aussi <b>${esc(c[0].nom)}</b> (valeur ${fr(c[0].valeur)}) ; `
           + `le rapport passerait à ${fr(c[1].r, 2)}. <button id="ajouter" data-id="${c[0].id}">L'ajouter</button></p>`
           : `<p class="contre">Contre-offre : aucun actif seul du partenaire ne suffit à combler l'écart ; retirer un actif donné.</p>`;
  }
  $("resultat").innerHTML = h;
  const b = $("ajouter");
  if (b) b.addEventListener("click", () => { etat.recoit.add(b.dataset.id); rendre(); });
}

const equipes = [...new Set(DATA.joueurs.map(j => j.equipe))].filter(e => e !== DATA.moi.equipe).sort();
$("partenaire").innerHTML = equipes.map(e => `<option>${esc(e)}</option>`).join("");
etat.partenaire = equipes[0];
$("partenaire").addEventListener("change", e => { etat.partenaire = e.target.value; etat.recoit.clear(); rendre(); });
$("filtre-donne").addEventListener("input", rendre);
$("filtre-recoit").addEventListener("input", rendre);
$("effacer").addEventListener("click", () => { etat.donne.clear(); etat.recoit.clear(); rendre(); });
rendre();
"""

CSS = """
* { box-sizing: border-box; }
body { margin: 0; background: #f6f7f9; color: #191919; line-height: 1.5;
       font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; }
main { max-width: 960px; margin: 0 auto; padding: 16px 12px 40px; }
header h1 { font-size: 1.5rem; margin: 8px 0 4px; }
header p { margin: 0; color: #666; font-size: .9rem; }
section { background: white; border: 1px solid #e4e6ea; border-radius: 10px; padding: 16px 14px; margin-top: 16px; }
section h2 { font-size: 1.1rem; margin: 0 0 8px; }
.cotes { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.cotes h2 { display: flex; justify-content: space-between; align-items: center; gap: 8px; flex-wrap: wrap;
            min-height: 38px; }
select, input[type=search], button { font: inherit; font-size: .9rem; padding: 6px 8px; border: 1px solid #ccd;
       border-radius: 6px; background: white; }
select { max-width: 100%; }
input[type=search] { width: 100%; margin-bottom: 8px; }
button { cursor: pointer; color: #1757ac; border-color: #257de0; }
.liste { max-height: 420px; overflow-y: auto; border: 1px solid #eee; border-radius: 6px; }
.actif { display: grid; grid-template-columns: 22px 1fr; column-gap: 6px; padding: 7px 8px;
         border-bottom: 1px solid #f0f0f0; cursor: pointer; font-size: .88rem; }
.actif input { grid-row: span 2; margin-top: 4px; accent-color: #257de0; }
.actif span { color: #666; font-size: .78rem; }
.actif.coche { background: #e6f0fc; }
.verdict { display: flex; gap: 12px; align-items: center; padding: 12px; border-radius: 8px; border: 1px solid; }
.verdict b { display: block; font-size: 1.2rem; }
.verdict span { font-size: .85rem; color: #333; }
.verdict .icone { font-size: 1.6rem; font-weight: bold; width: 32px; text-align: center; }
.ok { background: #eaf6ec; border-color: #1a7f37; } .ok .icone, .ok b { color: #1a7f37; }
.moyen { background: #fff6e5; border-color: #b26b00; } .moyen .icone, .moyen b { color: #8a5300; }
.non { background: #fdecec; border-color: #c62828; } .non .icone, .non b { color: #b3261e; }
.defile { overflow-x: auto; margin-top: 12px; }
table { border-collapse: collapse; font-size: .85rem; width: 100%; }
th, td { text-align: right; padding: 5px 8px; border-bottom: 1px solid #eee; }
th:first-child, td:first-child { text-align: left; }
th { background: #f6f7f9; font-weight: 600; }
tr.total td { font-weight: 600; border-top: 2px solid #ccc; }
h3 { font-size: 1rem; margin: 16px 0 4px; }
ol { padding-left: 20px; margin: 4px 0; font-size: .88rem; } li { margin-bottom: 6px; }
.note, .contre { font-size: .88rem; background: #f6f7f9; padding: 8px 10px; border-radius: 6px; }
.vide { color: #666; font-size: .9rem; }
.explication { font-size: .85rem; color: #444; margin: 0; }
footer { color: #888; font-size: .75rem; margin-top: 20px; text-align: center; }
@media (max-width: 640px) { .cotes { grid-template-columns: 1fr; } header h1 { font-size: 1.25rem; }
  section { padding: 12px 10px; } .liste { max-height: 300px; } }
"""


def nombre(x, d=2):
    return None if pd.isna(x) else round(float(x), d)


def donnees():
    """Toutes les données dont la page a besoin, en objets JSON simples."""
    e, valeurs, choix, cases, ferme = ae.charger_tout()
    moi = e[e["display_name"] == MOI].iloc[0]
    joueurs = [dict(id=f"j:{j['player_id']}", genre="joueur", nom=j["nom"], position=j["position"],
                    age=nombre(j["age"], 1), valeur=0.0 if pd.isna(j["valeur"]) else round(float(j["valeur"]), 2),
                    ppm=nombre(j["ppm_projete_2027"]), rang=int(j["rang"]), part=ae.part_immediate(j),
                    equipe=j["equipe"])
               for _, j in valeurs.iterrows()]
    choix_json = [dict(id=f"c:{c['saison']}:{c['ronde']}:{c['origine']}", genre="choix",
                       nom=f"{c['libelle']} (de {c['equipe_origine'].split(' (')[0]})",
                       valeur=round(float(c["valeur"]), 2), equipe=c["equipe_proprietaire"])
                  for _, c in choix.sort_values(["saison", "ronde", "rang_dans_ronde"]).iterrows()]
    reglages = dict(poids_statut=ae.POIDS_STATUT, poids_alignement=ae.POIDS_ALIGNEMENT,
                    consolidation=ae.CONSOLIDATION, seuil_accepter=ae.SEUIL_ACCEPTER,
                    seuil_refuser=ae.SEUIL_REFUSER, garde_fou=ae.GARDE_FOU_CONTENDER, matchs_saison=ae.MATCHS_SAISON)
    return dict(moi=dict(equipe=moi["equipe"], statut=moi["statut"], bilan=moi["bilan"], place=int(moi["place"])),
                joueurs=joueurs, choix=choix_json, cases=cases, ferme=bool(ferme), reglages=reglages)


def page(d):
    moi = d["moi"]
    donnees_js = json.dumps(d, ensure_ascii=False).replace("</", "<\\/")
    ferme = ("<p>La date limite des échanges est passée : cette analyse vaut pour la réouverture.</p>"
             if d["ferme"] else "")
    return f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Calculateur d'échange — {html.escape(moi['equipe'])}</title>
<style>{CSS}</style>
</head>
<body>
<main>
<header>
<h1>Calculateur d'échange — {html.escape(moi['equipe'])}</h1>
<p>Mis à jour le {date.today():%d/%m/%Y} · {moi['bilan']}, {moi['place']}ᵉ de la ligue · statut « {moi['statut']} »</p>
{ferme}
</header>
<section>
<p class="explication">Coche ce qu'izzi donne et ce qu'il reçoit. La valeur dynasty (US-11) de chaque côté est ajustée
selon le statut d'izzi (présent ou avenir), l'effet sur son meilleur alignement et une prime de consolidation
(un très bon joueur vaut plus que deux moyens). Même calcul que <code>analyse_echange.py</code> (US-17).</p>
</section>
<div class="cotes">
<section><h2>izzi donne <button id="effacer">Tout effacer</button></h2>
<input type="search" id="filtre-donne" placeholder="Filtrer par nom…"><div class="liste" id="liste-donne"></div></section>
<section><h2>izzi reçoit <select id="partenaire" aria-label="Équipe partenaire"></select></h2>
<input type="search" id="filtre-recoit" placeholder="Filtrer par nom…"><div class="liste" id="liste-recoit"></div></section>
</div>
<section><h2>Verdict</h2><div id="resultat"></div></section>
<footer>Généré par calculateur_echange.py (US-19). Réglages par défaut raisonnables, pas des valeurs mesurées ;
l'alignement ignore les blessures et les semaines de bye.</footer>
</main>
<script>
const DATA = {donnees_js};
{LOGIQUE}
{INTERFACE}
</script>
</body>
</html>
"""


def main():
    d = donnees()
    SORTIE.parent.mkdir(exist_ok=True)
    SORTIE.write_text(page(d), encoding="utf-8")
    print(f"Calculateur enregistré : {SORTIE} ({SORTIE.stat().st_size / 1e3:.0f} ko, {len(d['joueurs'])} joueurs, "
          f"{len(d['choix'])} choix)")


if __name__ == "__main__":
    main()
