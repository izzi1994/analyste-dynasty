"""Test d'US-19 : la page HTML calcule exactement comme analyse_echange.py.

Utilisation : python tests/test_calculateur_echange.py   (nécessite Google Chrome)

Le cœur JavaScript de la page (calculateur_echange.LOGIQUE) est exécuté dans Chrome sans interface, sur les
mêmes échanges que le script Python ; on compare le rapport reçu / donné, le verdict, la contre-offre et les raisons.
"""

import json
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import analyse_echange as ae  # noqa: E402
import calculateur_echange as ce  # noqa: E402

CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
ECHANGES = [
    ("CeeDee Lamb", "C.J. Stroud"),
    ("Tyler Warren,Antonio Williams", "Cam Ward"),
    ("Omarion Hampton,Ollie Gordon II", "Jonah Coleman"),
    ("Justin Herbert,2028 R1 izzi", "Bo Nix"),
    ("Garrett Wilson", "Bo Nix"),
    ("Malik Nabers", "C.J. Stroud"),
    ("Ashton Jeanty", "C.J. Stroud"),
]


def identifiant(actif):
    cle = actif["cle"]
    return f"j:{cle[1]}" if cle[0] == "joueur" else f"c:{cle[1]}:{cle[2]}:{cle[3]}"


def main():
    e, valeurs, choix, cases, _ = ae.charger_tout()
    attendus, cas = [], []
    for donne_txt, recoit_txt in ECHANGES:
        donne = [ae.trouver_actif(x, e, valeurs, choix) for x in donne_txt.split(",")]
        recoit = [ae.trouver_actif(x, e, valeurs, choix) for x in recoit_txt.split(",")]
        res = ae.analyser(donne, recoit, e, valeurs, choix, cases)
        contre = ae.contre_offre(res, e, valeurs, choix, cases) if res["verdict"] == "CONTRE-OFFRE" else None
        attendus.append(dict(r=round(res["r"], 4), verdict=res["verdict"], raisons=ae.raisons(res),
                             contre=contre[0]["nom"] if contre else None))
        cas.append(dict(donne=[identifiant(a) for a in donne], recoit=[identifiant(a) for a in recoit]))

    script = f"""
const DATA = {json.dumps(ce.donnees(), ensure_ascii=False)};
{ce.LOGIQUE}
const CAS = {json.dumps(cas)};
const sortie = CAS.map(c => {{
  const res = analyser(c.donne.map(id => ACTIFS[id]), c.recoit.map(id => ACTIFS[id]));
  const contre = res.verdict === "CONTRE-OFFRE" ? contreOffre(res) : null;
  return {{r: Math.round(res.r * 1e4) / 1e4, verdict: res.verdict, raisons: raisons(res),
           contre: contre ? contre[0].nom : null}};
}});
document.getElementById("sortie").textContent = JSON.stringify(sortie);
"""
    with tempfile.TemporaryDirectory() as dossier:
        page = Path(dossier) / "test.html"
        page.write_text(f'<!DOCTYPE html><meta charset="utf-8"><pre id="sortie"></pre><script>{script}</script>',
                        encoding="utf-8")
        dom = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--dump-dom", page.as_uri()],
                             capture_output=True, text=True, timeout=120).stdout
    texte = dom.split('<pre id="sortie">')[1].split("</pre>")[0]
    obtenus = json.loads(texte.replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&"))

    echecs = 0
    for (donne_txt, recoit_txt), a, o in zip(ECHANGES, attendus, obtenus):
        ok = a == o
        echecs += not ok
        print(f"{'OK ' if ok else 'ÉCHEC'} {donne_txt} → {recoit_txt} : Python {a['r']} {a['verdict']} "
              f"{a['contre'] or ''} | page {o['r']} {o['verdict']} {o['contre'] or ''}")
        if not ok:
            for k in a:
                if a[k] != o[k]:
                    print(f"   {k} :\n   Python {a[k]}\n   page   {o[k]}")
    print(f"\n{len(ECHANGES) - echecs}/{len(ECHANGES)} échanges identiques entre la page et analyse_echange.py.")
    sys.exit(1 if echecs else 0)


if __name__ == "__main__":
    main()
