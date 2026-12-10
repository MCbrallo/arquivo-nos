"""
A concentración parcelaria, parroquia a parroquia. E a porta que a vixía.

## Que é isto e por que non o ten ninguén

Entre os anos sesenta e hoxe, o Estado e despois a Xunta refixeron o mapa
das leiras de media Galicia: xuntaron parcelas pequenas en fincas grandes,
abriron pistas e redebuxaron os lindes. Hai **841 zonas con acordo firme**,
cada unha co seu decreto, a súa superficie, cantos propietarios tiña e
**cantas parcelas había antes e cantas fincas quedaron despois**.

Ese último par de cifras é o dato. Non di «mudou o campo»: di canto.

O que faltaba era baixalo da escala do concello á da parroquia, que é a
escala coa que a xente de aquí di de onde é. Isto faino, e faino **pola
xeometría**: mírase que parroquias toca cada zona e canto de cada unha
cubre. Casar por nome sería máis doado e estaría mal, porque as zonas
chámanse como as aldeas («Montouto - Folgoso») e non como as parroquias.

## O que NON se afirma

Dentro dunha zona concentrada hai microtopónimos recollidos: nomes de leiras
que a xente aínda di. É tentador escribir que a concentración os borrou.
**Non se pode.** Un nome pode sobrevivir á leira, e un nome pode perderse
sen que houbese concentración ningunha.

Así que se di o que si se sabe: cantos nomes recollidos caen dentro dunha
zona que se concentrou, e o ano no que a leira que os levaba deixou de
existir como tal. A relación entre as dúas cousas déixase a quen le, que
para iso está o dato ao lado.

## A porta

Esta mesma peza é a porta. Comproba que **cada zona ten polo menos unha
parroquia asignada por xeometría**, que a suma das partes non se pasa da
zona, e que ningunha asignación saíu dun nome.

    python scripts/concentracion-parroquia.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
from rutas import Datos  # noqa: E402

WEB = Datos()
ZONAS = RAIZ / "data" / "silver" / "concentracion.geojson"
SAIDA = WEB / "concentracion-parroquia.json"

# Por baixo disto, a zona apenas roza a parroquia: son os píxeles de
# desaxuste entre dous debuxos que veñen de dous organismos distintos. Unha
# parroquia á que lle toca o dous por cento dunha zona non se concentrou.
MINIMO = 0.02


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    from shapely.geometry import shape
    from shapely.strtree import STRtree

    zonas = json.loads(ZONAS.read_text(encoding="utf-8"))["features"]

    # As parroquias, as 3.785, cos seus polígonos.
    pxeo, puri, pnome, pine = [], [], [], []
    for g in sorted((WEB / "parroquias").glob("*.geojson")):
        for ft in json.loads(g.read_text(encoding="utf-8"))["features"]:
            xe = ft.get("geometry")
            if not xe:
                continue
            pr = ft["properties"]
            pxeo.append(shape(xe).buffer(0))
            puri.append(pr.get("uri") or "")
            pnome.append(pr.get("n") or "")
            pine.append(pr.get("ine") or "")
    arbore = STRtree(pxeo)
    print(f"  {len(zonas)} zonas contra {len(pxeo):,} parroquias")

    por_parroquia: dict[str, list] = {}
    sen_parroquia: list[str] = []
    desbordan: list[str] = []

    for ft in zonas:
        xe = ft.get("geometry")
        if not xe:
            sen_parroquia.append(ft["properties"].get("n") or "(sen nome)")
            continue
        pol = shape(xe).buffer(0)
        area = pol.area
        if area <= 0:
            sen_parroquia.append(ft["properties"].get("n") or "(sen nome)")
            continue
        pr = ft["properties"]
        partes = []
        for i in arbore.query(pol):
            corte = pol.intersection(pxeo[i]).area
            if corte / area >= MINIMO:
                partes.append((i, corte / area))
        if not partes:
            sen_parroquia.append(pr.get("n") or "(sen nome)")
            continue
        # A suma non pode pasar de un: se pasa, hai parroquias que se
        # solapan e o dato de abaixo estaría inflado.
        if sum(p for _, p in partes) > 1.04:
            desbordan.append(pr.get("n") or "(sen nome)")
        for i, parte in sorted(partes, key=lambda x: -x[1]):
            por_parroquia.setdefault(puri[i], []).append({
                "id": pr.get("id"),
                "n": pr.get("n"),
                "decreto": pr.get("decreto"),
                "acordo": pr.get("acordo_firme"),
                "fase": pr.get("fase"),
                # A superficie que lle toca a ESTA parroquia, non a da zona
                # enteira: unha zona reparte entre varias e sumar a total en
                # cada unha daría un país concentrado tres veces.
                "ha": round((pr.get("ha") or 0) * parte, 1),
                "parte": round(parte, 3),
                "parcelas_antes": pr.get("parcs"),
                "fincas_despois": pr.get("fincas"),
                "propietarios": pr.get("propietarios"),
            })

    # ── os nomes que están dentro dunha zona concentrada ─────────────────
    #
    # Non se di que desaparecesen. Dise cantos hai dentro, que é o que se
    # sabe. A relación entre as dúas cousas non a afirma este ficheiro.
    #
    # E tamén por xeometría. O topónimo trae `pa`, pero é o NOME da
    # parroquia, non o seu identificador; casalo por nome sería a mesma
    # trampa que esta peza evita coas zonas. Mírase onde cae o punto.
    dentro: dict[str, int] = {}
    from shapely.geometry import Point
    from shapely.ops import unary_union

    zonas_xeo = unary_union([shape(f["geometry"]).buffer(0)
                             for f in zonas if f.get("geometry")])
    mirados = 0
    for g in sorted((WEB / "toponimia").glob("*.geojson")):
        for ft in json.loads(g.read_text(encoding="utf-8"))["features"]:
            xe = ft.get("geometry") or {}
            if xe.get("type") != "Point":
                continue
            mirados += 1
            pt = Point(*xe["coordinates"][:2])
            if not zonas_xeo.contains(pt):
                continue
            for i in arbore.query(pt):
                if puri[i] in por_parroquia and pxeo[i].contains(pt):
                    dentro[puri[i]] = dentro.get(puri[i], 0) + 1
                    break
    print(f"  {mirados:,} topónimos recollidos mirados contra as zonas")

    doc = {
        "actualizado": json.loads(
            (WEB / "concentracion-resumo.json").read_text(encoding="utf-8")
        ).get("actualizado"),
        "fonte": "Concentracións parcelarias con acordo firme "
                 "(Plan Básico Autonómico, Xunta de Galicia)",
        "atribucion": "Fonte dos datos: Xunta de Galicia",
        "nota": "A asignación a parroquia é por xeometría, non por nome: as "
                "zonas chámanse como as aldeas. A superficie que se dá é a "
                "parte da zona que cae nesta parroquia. Os topónimos que se "
                "contan son os recollidos que caen dentro dunha zona "
                "concentrada; non se afirma que a concentración os fixese "
                "desaparecer, porque iso non se pode saber deste dato.",
        "parroquias": {u: {"zonas": z, "toponimos_dentro": dentro.get(u, 0)}
                       for u, z in sorted(por_parroquia.items())},
    }
    SAIDA.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")),
                     encoding="utf-8")

    kb = SAIDA.stat().st_size // 1024
    print(f"  {len(por_parroquia):,} parroquias con concentración · "
          f"{sum(dentro.values()):,} topónimos recollidos dentro dunha zona "
          f"· {kb} kB")

    fallos = []
    if sen_parroquia:
        fallos.append(f"{len(sen_parroquia)} zonas sen parroquia pola "
                      f"xeometría: {sen_parroquia[:4]}")
    if desbordan:
        fallos.append(f"{len(desbordan)} zonas reparten máis do cento por "
                      f"cento entre parroquias: {desbordan[:4]}")
    if fallos:
        print()
        for f in fallos:
            print(f"  ✗ {f}")
        return 1
    print("\n  ✓ toda zona ten parroquia, e ningunha se reparte de máis")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
