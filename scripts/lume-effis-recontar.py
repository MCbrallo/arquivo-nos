"""
O resumo do EFFIS non cadraba coa capa que se debuxa, e cadrar é obrigatorio.

`lume-effis-resumo.json` declaraba 3.158 áreas e 445.365 hectáreas. O seu
propio `por_concello` sumaba 1.094 e 277.573. E a capa que de verdade se
debuxa no mapa ten 1.136 áreas e 324.957 hectáreas. Tres cifras distintas
para a mesma cousa, e a que se lle amosaba á persoa era a máis alta.

A causa non está no código actual: `lume_effis.py` escribe hoxe
`total.n = len(saida)` e constrúe o resumo no mesmo bucle que a capa, así
que a coincidencia está garantida por construción. O ficheiro do disco é
anterior a esa corrección e ninguén o volveu xerar.

Isto reconstrúe o resumo da propia capa, que é o único que se pode facer
sen inventar: cada área xa leva dentro o seu ano, as súas hectáreas e o seu
concello, postos polo conector. Non se colleita nada e non se estima nada.
Os metadatos que non se poden derivar da capa (a nota, a atribución, a
clase de evidencia) consérvanse tal e como estaban.

A invariante queda vixiada por `scripts/asignacions.py`, para que un
resumo e unha capa non poidan volver contar cousas distintas.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
# ── onde vive cada cousa ─────────────────────────────────────────────────
# `WEB / "toponimia"` non devolve o mesmo ca `WEB / "figuras"`: os tres
# grandes viven fóra do que se serve (ver scripts/rutas.py). Isto resólvese
# aquí para que ningún dos cen sitios que usan `WEB / algo` teña que sabelo.
sys.path.insert(0, str(RAIZ / "scripts"))
from rutas import Datos  # noqa: E402
WEB = Datos()


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    capa = json.loads((WEB / "lume-effis.geojson").read_text(encoding="utf-8"))
    ruta = WEB / "lume-effis-resumo.json"
    doc = json.loads(ruta.read_text(encoding="utf-8"))

    resumo: dict[str, dict] = {}
    anos: set[int] = set()
    n = 0
    ha_total = 0.0
    for f in capa["features"]:
        pr = f["properties"]
        ine = pr.get("ine")
        if not ine:
            print(f"  ✗ hai áreas sen concello na capa: o conector ten que "
                  f"volver correr, isto non se pode arranxar contando")
            return 1
        ha = float(pr.get("ha") or 0)
        n += 1
        ha_total += ha
        if pr.get("a"):
            anos.add(int(pr["a"]))
        rc = resumo.setdefault(ine, {"n": 0, "ha": 0.0})
        rc["n"] += 1
        rc["ha"] = round(rc["ha"] + ha, 1)

    vello = doc.get("total") or {}
    doc["anos"] = sorted(anos)
    doc["total"] = {"n": n, "ha": round(ha_total, 1)}
    doc["por_concello"] = dict(sorted(resumo.items()))
    doc["nota_reconto"] = (
        "O reconto sae de contar a capa que se debuxa, área por área. Se o "
        "mapa amosa mil cento trinta e seis lumes, aquí pon mil cento trinta "
        "e seis."
    )
    ruta.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")),
                    encoding="utf-8")

    print(f"  o resumo dicía {vello.get('n', 0):,} áreas e "
          f"{vello.get('ha', 0):,.0f} ha")
    print(f"  a capa ten {n:,} áreas e {ha_total:,.0f} ha en {len(resumo)} "
          f"concellos, e é o que se debuxa")
    print(f"  ✓ o resumo e a capa contan o mesmo")
    return 0


if __name__ == "__main__":
    sys.exit(main())
