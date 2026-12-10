"""
O monte veciñal en man común, como capa do mapa.

## Por que isto importa

Hai **3.290 montes veciñais en man común** clasificados en Galicia. Non son
públicos nin privados: son dunha comunidade de veciños, unha figura xurídica
que non existe en case ningún outro sitio de Europa. Ocupan preto dun cuarto
do país.

Estaban colleitados, contados na ficha de cada concello, e **non se vían no
mapa**. Un cuarto de Galicia.

## E o que se pode mirar debaixo

O atlas xa ten a capa de lume: 4.376 perímetros do SIRFOG e as áreas do
EFFIS. Poñer o monte comunal debaixo é un dos mapas que este país precisa e
que ninguén ten publicado así.

**Cautela, e vai escrita na lenda:** ensinar dúas capas xuntas non demostra
unha causa. Dise o que se ve e non se conclúe. Que un perímetro de lume caia
sobre un monte veciñal é un feito; por que caeu, non o di este mapa.

## O peso

As xeometrías cruas son **setenta e catro megas**. Isto simplifícaas a mil
diezmilésimas de grao, uns oitenta metros, que é moito menos do que se
distingue no zoom no que se mira unha superficie de centos de hectáreas, e
deixa o ficheiro en tres. Pídese só cando se acende a capa.

    python scripts/montes-capa.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
from rutas import Datos  # noqa: E402

WEB = Datos()
SILVER = RAIZ / "data" / "silver" / "montes.geojson"
SAIDA = WEB / "montes.geojson"

# Uns oitenta metros. Un monte veciñal ten centos de hectáreas: a oitenta
# metros de tolerancia segue tendo a mesma forma, e o ficheiro baixa de
# setenta e catro megas a tres.
TOLERANCIA = 0.001


def _sen_z(g: dict) -> dict:
    """Fóra a terceira compoñente.

    O ficheiro da Xunta trae as coordenadas con Z, e nalgúns polígonos ese
    Z vén a `null`. Shapely non o admite e rebenta cun `float(None)` que non
    di de que polígono fala.
    """
    def limpar(x):
        if not isinstance(x[0], list):
            return [x[0], x[1]]
        return [limpar(y) for y in x]
    return {"type": g["type"], "coordinates": limpar(g["coordinates"])}


def _redondear(g, dec: int = 5):
    """Cinco decimais, que é un metro.

    `mapping()` devolve os flotantes enteiros de shapely, con dezasete
    cifras. Nunha xeometría xa simplificada a oitenta metros, quince desas
    cifras son ruído que ocupa a metade do ficheiro.
    """
    def rec(x):
        if isinstance(x, (int, float)):
            return round(float(x), dec)
        return [rec(y) for y in x]
    return {"type": g["type"], "coordinates": rec(g["coordinates"])}


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if not SILVER.exists():
        print("  · non hai montes no silver: sáltase")
        return 0

    from shapely.geometry import mapping, shape

    d = json.loads(SILVER.read_text(encoding="utf-8"))
    fóra, perdidos = [], []
    ha_total = 0.0

    for f in d["features"]:
        pr = f.get("properties") or {}
        try:
            g = shape(_sen_z(f["geometry"])).buffer(0).simplify(TOLERANCIA)
        except Exception:                                    # noqa: BLE001
            perdidos.append(pr.get("n") or pr.get("id") or "(sen nome)")
            continue
        if g.is_empty:
            perdidos.append(pr.get("n") or pr.get("id") or "(sen nome)")
            continue
        ha = float(pr.get("ha") or 0)
        ha_total += ha
        fóra.append({
            "type": "Feature",
            "properties": {
                "ine": pr.get("ine"),
                # O nome do monte vai en maiúsculas na fonte e é ilexible
                # nunha cartela. A comunidade titular é o que a xente
                # recoñece: «FERVENZAS», a parroquia.
                "c": (pr.get("comunidade") or "").title() or None,
                "ha": round(ha, 1),
                "d": (pr.get("clasificado") or "")[:4] or None,
                "x": pr.get("xestion"),
            },
            "geometry": _redondear(mapping(g)),
        })

    doc = {
        "type": "FeatureCollection",
        "fonte": "Montes veciñais en man común (Plan Básico Autonómico, "
                 "Xunta de Galicia)",
        "atribucion": "Fonte dos datos: Xunta de Galicia",
        "licenza": "CC-BY-SA-4.0",
        "nota": "Non son públicos nin privados: son dunha comunidade de "
                "veciños. A superficie que se dá é a clasificada, e o ano é "
                "o da clasificación, non o da orixe do monte, que é moito "
                "máis vella.",
        "nota_lume": "Se se acende tamén a capa de lume, o que se ve é que "
                     "dous debuxos coinciden. Iso non demostra unha causa e "
                     "aquí non se conclúe ningunha.",
        "n": len(fóra),
        "hectareas": round(ha_total),
        "features": fóra,
    }
    # Cinco decimais: a un metro, e o dobre dos que fan falla despois de
    # simplificar a oitenta.
    txt = json.dumps(doc, ensure_ascii=False, separators=(",", ":"))
    SAIDA.write_text(txt, encoding="utf-8")

    mb = SAIDA.stat().st_size / 1024 / 1024
    print(f"  {len(fóra):,} montes veciñais · {round(ha_total):,} hectáreas "
          f"· {mb:.1f} MB")
    if perdidos:
        print(f"  ⚠ {len(perdidos)} sen xeometría utilizable: {perdidos[:4]}")

    fallos = []
    if len(fóra) < 3000:
        fallos.append(f"só {len(fóra)} montes: a colleita trae 3.290")
    if mb > 6:
        fallos.append(f"{mb:.1f} MB é demasiado para unha capa que se pide "
                      f"enteira; sube a tolerancia")
    for chave in ("atribucion", "licenza", "nota_lume"):
        if not (doc.get(chave) or "").strip():
            fallos.append(f"falta «{chave}»")
    if fallos:
        print()
        for x in fallos:
            print(f"  ✗ {x}")
        return 1
    print("\n  ✓ o monte comunal pode debuxarse, coa súa cita e coa súa "
          "cautela")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
