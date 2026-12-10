"""
As zonas de concentración parcelaria, como capa do mapa.

## O que faltaba

`concentracion-parroquia.py` xa baixou o dato á parroquia e a ficha xa di
«onde había 3.873 parcelas quedaron 882 fincas». O que non se vía era
**onde**: as 841 zonas están debuxadas e non se debuxaban.

E aquí a forma importa máis ca noutras capas. Unha zona de concentración non
é un punto nin unha estatística: é un anaco de país no que se borraron os
lindes de milleiros de leiras e se abriron pistas novas. Vela ao lado do voo
de 1956 é ver as dúas cousas: como era e como quedou.

Por iso esta capa e o comparador de épocas non se estorban. Acéndese sobre
calquera fondo, tamén sobre a ortofoto vella.

## O peso

Corenta e oito megas de xeometría crua. Simplifícanse a uns sesenta e cinco
metros e redondéanse a cinco decimais: **dous megas**, e só se piden ao
acender a capa.

    python scripts/concentracion-capa.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
from rutas import Datos  # noqa: E402

WEB = Datos()
SILVER = RAIZ / "data" / "silver" / "concentracion.geojson"
SAIDA = WEB / "concentracion.geojson"

# Uns sesenta e cinco metros. Unha zona de concentración ten centos ou miles
# de hectáreas: a esa tolerancia segue tendo a súa forma, e o ficheiro baixa
# de corenta e oito megas a dous.
TOLERANCIA = 0.0008


def _redondear(g, dec: int = 5):
    def rec(x):
        if isinstance(x, (int, float)):
            return round(float(x), dec)
        return [rec(y) for y in x]
    return {"type": g["type"], "coordinates": rec(g["coordinates"])}


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if not SILVER.exists():
        print("  · non hai concentración no silver: sáltase")
        return 0

    from shapely.geometry import mapping, shape

    d = json.loads(SILVER.read_text(encoding="utf-8"))
    fóra, perdidas = [], []
    ha_total = 0.0
    antes = despois = 0

    for f in d["features"]:
        pr = f.get("properties") or {}
        try:
            g = shape(f["geometry"]).buffer(0).simplify(TOLERANCIA)
        except Exception:                                    # noqa: BLE001
            perdidas.append(pr.get("n") or "(sen nome)")
            continue
        if g.is_empty:
            perdidas.append(pr.get("n") or "(sen nome)")
            continue
        ha = float(pr.get("ha") or 0)
        ha_total += ha
        antes += int(pr.get("parcs") or 0)
        despois += int(pr.get("fincas") or 0)
        fóra.append({
            "type": "Feature",
            "properties": {
                "ine": pr.get("ine"),
                "n": pr.get("n"),
                # O ano do acordo firme, que é cando a leira vella deixa de
                # existir de dereito. O do decreto é cando empeza o proceso,
                # e entre os dous poden pasar quince anos.
                "a": (pr.get("acordo_firme") or pr.get("decreto") or "")[:4]
                     or None,
                "ha": round(ha, 1),
                "p": pr.get("parcs"),
                "f": pr.get("fincas"),
            },
            "geometry": _redondear(mapping(g)),
        })

    doc = {
        "type": "FeatureCollection",
        "fonte": "Concentracións parcelarias con acordo firme "
                 "(Plan Básico Autonómico, Xunta de Galicia)",
        "atribucion": "Fonte dos datos: Xunta de Galicia",
        "licenza": "CC-BY-SA-4.0",
        "nota": "O ano é o do acordo firme, cando as leiras vellas deixan de "
                "existir de dereito. Entre o decreto que abre o proceso e ese "
                "acordo poden pasar quince anos.",
        "n": len(fóra),
        "hectareas": round(ha_total),
        "parcelas_antes": antes,
        "fincas_despois": despois,
        "features": fóra,
    }
    SAIDA.write_text(json.dumps(doc, ensure_ascii=False,
                                separators=(",", ":")), encoding="utf-8")

    mb = SAIDA.stat().st_size / 1024 / 1024
    print(f"  {len(fóra)} zonas · {round(ha_total):,} hectáreas · "
          f"{antes:,} parcelas pasaron a ser {despois:,} fincas · {mb:.1f} MB")
    if perdidas:
        print(f"  ⚠ {len(perdidas)} sen xeometría utilizable: {perdidas[:4]}")

    fallos = []
    if len(fóra) < 800:
        fallos.append(f"só {len(fóra)} zonas: a colleita trae 841")
    if mb > 5:
        fallos.append(f"{mb:.1f} MB é demasiado; sube a tolerancia")
    if despois >= antes:
        fallos.append("as fincas de despois non son menos ca as parcelas de "
                      "antes: algo se leu ao revés")
    for chave in ("atribucion", "licenza", "nota"):
        if not (doc.get(chave) or "").strip():
            fallos.append(f"falta «{chave}»")
    if fallos:
        print()
        for x in fallos:
            print(f"  ✗ {x}")
        return 1
    print("\n  ✓ as zonas poden debuxarse, coa súa cita e coas dúas cifras")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
