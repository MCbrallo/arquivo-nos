"""
Cantas parroquias ten Galicia, contadas na norma que o di.

## O problema, e por que era un problema de verdade

Tres fontes oficiais discrepan e nós usabamos unha sen dicir cal:

  · **IDEG: 3.785.** É a que serve as xeometrías, e é a que debuxamos.
  · **Decreto 27/2026: 3.781.** É a norma que aproba o Nomenclátor de
    Galicia, publicada no DOG do 10 de abril de 2026.
  · **INE: 3.772.**

A auditoría de contido marcouno: a nosa cifra é oficial, pero non se dicía
de cal se falaba, e «Galicia ten 3.785 parroquias» é unha afirmación que a
norma non sostén.

**Decisión: a cifra canónica é a do Decreto.** É a norma, e unha norma non se discute cun ficheiro de
xeometrías.

## E por que isto conta e non escribe un número

Porque 3.781 non se pode escribir a man. Nin sequera aparece no texto do
decreto: o decreto ten un anexo cos nomes oficiais e hai que **contalos**.

O anexo ten unha forma clara e estable:

    A Coruña
    ABEGONDO                      ← concello, en maiúsculas
    • Abegondo (Santaia)          ← parroquia, con viñeta
     - Adro, O                    ← lugar, con guión

Así que se conta a viñeta. Se algún día un decreto novo aproba outro
Nomenclátor, isto volve correr e dá o que dea.

O decreto gárdase no bronce coma calquera outra colleita.

    python scripts/nomenclator-decreto.py
"""

from __future__ import annotations

import datetime as dt
import html
import json
import re
import sys
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
from rutas import Datos  # noqa: E402

WEB = Datos()
BRONZE = RAIZ / "data" / "bronze" / "dog-nomenclator"
SAIDA = WEB / "nomenclator.json"

DECRETO = "Decreto 27/2026, do 30 de marzo, polo que se aproba o "\
          "Nomenclátor de Galicia"
URL = ("https://www.xunta.gal/dog/Publicados/2026/20260410/"
       "AnuncioG0766-080426-0003_gl.html")
DOG = "DOG núm. 66, do 10 de abril de 2026"
UA = ("ArquivoNos/0.1 (atlas de memoria territorial de Galicia, "
      "non commercial; contacto: https://arquivonos.com)")

# As outras dúas cifras oficiais, para poder dicir a discrepancia. Non se
# usan para afirmar nada: dise que existen e canto valen.
INE = 3772


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")

    # O decreto, do bronce se xa está. Catro megas: non se pide dúas veces.
    gardados = sorted(BRONZE.glob("*/decreto.html")) if BRONZE.exists() else []
    if gardados:
        bruto = gardados[-1].read_text(encoding="utf-8")
        print(f"  decreto do bronce ({gardados[-1].parent.name})")
    else:
        r = urllib.request.urlopen(
            urllib.request.Request(URL, headers={"User-Agent": UA}),
            timeout=240)
        bruto = r.read().decode("utf-8", "replace")
        d = BRONZE / dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H%M%SZ")
        d.mkdir(parents=True, exist_ok=True)
        (d / "decreto.html").write_text(bruto, encoding="utf-8")
        print(f"  decreto baixado: {len(bruto) // 1024} kB")

    i = bruto.find("ANEXO")
    if i < 0:
        print("  x o decreto non trae anexo: ou mudou a páxina ou baixou mal")
        return 1
    texto = html.unescape(re.sub(r"<[^>]+>", "\n", bruto[i:]))
    liñas = [x.strip() for x in texto.split("\n") if x.strip()]
    parroquias = [x for x in liñas if x.startswith("•")]
    lugares = [x for x in liñas if x.startswith("-")]

    # As nosas, as que se debuxan.
    nosas = sum(len(json.loads(g.read_text(encoding="utf-8"))["features"])
                for g in (WEB / "parroquias").glob("*.geojson"))

    doc = {
        "actualizado": dt.date.today().isoformat(),
        "fonte": DECRETO,
        "onde": DOG,
        "url": URL,
        "atribucion": "Fonte dos datos: Xunta de Galicia",
        "metodo": "Contadas as entradas de parroquia do anexo do decreto, "
                  "que van marcadas cunha viñeta. O propio texto non dá "
                  "ningún total.",
        "parroquias": len(parroquias),
        "lugares": len(lugares),
        # A discrepancia dise, non se agocha: tres fontes oficiais e tres
        # cifras. A canónica é a da norma; as outras dúas son o que son.
        "outras_cifras": {
            "IDEG, xeometrías servidas": nosas,
            "INE": INE,
        },
        "nota_discrepancia": "Tres fontes oficiais dan tres cifras. A que se "
                             "usa é a do Decreto, que é a norma. As "
                             "xeometrías que se debuxan veñen do IDEG e son "
                             "unhas poucas máis: cando se fala de cantas "
                             "parroquias hai, dise a do decreto; cando se "
                             "fala de cantas se debuxan, dise a outra.",
    }
    SAIDA.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")

    print(f"  {len(parroquias):,} parroquias e {len(lugares):,} lugares no "
          f"anexo do decreto")
    print(f"  nós debuxamos {nosas:,} xeometrías do IDEG · o INE di {INE:,}")

    fallos = []
    if not 3500 <= len(parroquias) <= 4000:
        fallos.append(f"{len(parroquias)} parroquias no anexo non ten sentido: "
                      f"ou mudou a forma do documento ou baixou a metade")
    if not 30000 <= len(lugares) <= 45000:
        fallos.append(f"{len(lugares)} lugares no anexo non ten sentido")
    if fallos:
        print()
        for f in fallos:
            print(f"  ✗ {f}")
        return 1
    print("\n  ✓ a cifra oficial de parroquias sae contada da súa norma")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
