"""
Os que marcharon: do silver ao que se serve, e a porta que o vixía.

Colle `data/silver/emigracion.json` e deixa en `datos/emigracion.json` o que
a ficha precisa, sen o que non. E comproba, na mesma pasada, as tres cousas
que poden facer que isto minta:

  1. **Que os destinos non sumen máis de cen.** A táboa do IGE dá o reparto
     a dous niveis, continente e país: «América 88,99» e «Uruguai 27,13» son
     o mesmo reparto contado dúas veces, e sumalos daría douscentos por
     cento. O conector quita os continentes; isto comproba que os quitou.

  2. **Que o saldo non se lea como emigrantes.** O saldo exterior é
     entradas menos saídas: un menos vinte non son vinte que marcharon, son
     vinte máis dos que volveron. A nota que o explica ten que viaxar co
     dato, e aquí compróbase que viaxa.

  3. **Que estea o aviso do IGE.** Os seus termos obrigan a publicalo
     literal, e non se publica se non chega ata a folla de fontes.

    python scripts/emigracion.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
from rutas import Datos  # noqa: E402

WEB = Datos()
SILVER = RAIZ / "data" / "silver" / "emigracion.json"
SAIDA = WEB / "emigracion.json"


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if not SILVER.exists():
        print("  x non hai colleita. Córrese con:")
        print("      python -c \"import sys;sys.path.insert(0,'packages/ingest');"
              "from pathlib import Path;"
              "from arquivo_nos_ingest.emigracion import ingerir_emigracion;"
              "print(ingerir_emigracion(Path('.')))\"")
        return 1

    d = json.loads(SILVER.read_text(encoding="utf-8"))
    fallos: list[str] = []

    por = {}
    for ine, v in d["por_concello"].items():
        dest = v.get("destinos") or []
        suma = sum(x[1] for x in dest)
        if suma > 100.5:
            fallos.append(f"{ine}: os destinos suman {suma:.1f} %, así que "
                          f"hai continentes mesturados con países")
        por[ine] = {
            "ext": v.get("exterior") or [],
            "taxa": (v.get("taxa") or {}).get("emigracion_exterior"),
            "taxa_ano": (v.get("taxa") or {}).get("ano"),
            "dest": dest[:6],
        }

    for chave in ("aviso", "nota_saldo", "nota_destinos", "fonte", "url"):
        if not (d.get(chave) or "").strip():
            fallos.append(f"falta «{chave}» no dato: sen el a ficha non pode "
                          f"dicir o que está a ensinar")

    doc = {
        "actualizado": d["actualizado"],
        "fonte": d["fonte"], "url": d["url"], "aviso": d["aviso"],
        "nota_saldo": d["nota_saldo"], "nota_destinos": d["nota_destinos"],
        "anos": d["anos"],
        "por_concello": por,
    }
    SAIDA.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")),
                     encoding="utf-8")

    con_dest = sum(1 for v in por.values() if v["dest"])
    kb = SAIDA.stat().st_size // 1024
    print(f"  {len(por)} concellos · saldo exterior de {d['anos'][0]} a "
          f"{d['anos'][-1]} · {con_dest} con reparto por país · {kb} kB")

    if fallos:
        print()
        for f in fallos[:12]:
            print(f"  ✗ {f}")
        return 1
    print("\n  ✓ o reparto non se conta dúas veces e as advertencias viaxan "
          "co dato")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
