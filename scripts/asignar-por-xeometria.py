"""
Corrixe o `ine` dos elementos que non caen no concello que declaran.

O ADR-0067 díxoo despois do rexistro vitícola: **un código que case acerta é
peor que ningún**, e cando hai coordenada, a xeometría manda. Aquí aplícase
esa mesma regra ao resto do servido.

O caso que o destapou: unha vivenda da rúa Churruca cuxa ficha di parroquia
«Camariñas (San Xurxo)», ten a coordenada en Camariñas, e leva o código INE
15017, que é Cambre. Camariñas é o 15016. É un desprazamento de un no
catálogo de orixe, e nós copiabámolo tal cal a noventa e un quilómetros de
distancia.

## O que fai, e o que non

Só toca o que está **claramente** fóra: máis de trescentos metros do
concello que declara. Por baixo diso non se toca nada, porque unha ponte
entre dous concellos está na raia dos dous por definición, e un peirao ou un
faro están no mar porque é o seu sitio.

Non inventa coordenadas nin move puntos: **move o código para onde está o
punto**, que é o contrario. E deixa constancia: cada elemento corrixido
garda `ine_orixe` co que dicía a fonte, para que se poida auditar e para que
se poida avisar á Xunta.

Se o punto non cae en ningún concello está, case sempre, no mar. E o mar
non está fóra de Galicia cando o que se rexistra son nomes de lugar: «O
Petón de Nois», «O Preverso de Fóra» ou «A Ventoeira» son penedos e marcas
de pesca, e a microtoponimia mariña é parte do que se colleitou. Eses
déixanse co código do concello ao que pertence esa costa. Só se marca o que
estea a máis de vinte e cinco quilómetros, que xa non é unha marca de pesca
senón un erro de coordenada.

    python scripts/asignar-por-xeometria.py
"""

from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
# ── onde vive cada cousa ─────────────────────────────────────────────────
# `WEB / "toponimia"` non devolve o mesmo ca `WEB / "figuras"`: os tres
# grandes viven fóra do que se serve (ver scripts/rutas.py). Isto resólvese
# aquí para que ningún dos cen sitios que usan `WEB / algo` teña que sabelo.
sys.path.insert(0, str(RAIZ / "scripts"))
from rutas import Datos  # noqa: E402
WEB = Datos()

RAIA_M = 300
GRAO_M = 111_000

# As capas con coordenada e con `ine` por elemento.
POR_CONCELLO = ("patrimonio", "toponimia", "entidades")
SOLTAS = ("ocultas.geojson", "bic.geojson", "senlleiras.geojson",
          "museos.geojson", "lonxas.geojson")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    from shapely.geometry import Point, shape
    from shapely.strtree import STRtree

    cc = json.loads((WEB / "concellos.geojson").read_text(encoding="utf-8"))
    xeos = [shape(f["geometry"]).buffer(0) for f in cc["features"]]
    ines = [f["properties"]["ine"] for f in cc["features"]]
    por_ine = dict(zip(ines, xeos))
    arbore = STRtree(xeos)
    nomes = {e["ine"]: e["n"] for e in
             json.loads((WEB / "indice.json").read_text(encoding="utf-8"))
             if e.get("tipo") == "concello"}

    def onde_cae(p: Point) -> str | None:
        for i in arbore.query(p):
            if xeos[i].contains(p):
                return ines[i]
        return None

    def revisar(ft: dict) -> tuple[str, str | None]:
        """('ben' | 'raia' | 'movido' | 'mar' | 'lonxe', o ine novo se cambia)."""
        pr, xe = ft.get("properties", {}), ft.get("geometry") or {}
        ine = pr.get("ine")
        if xe.get("type") != "Point" or not ine or ine not in por_ine:
            return "ben", None
        p = Point(*xe["coordinates"][:2])
        if por_ine[ine].contains(p):
            return "ben", None
        if por_ine[ine].distance(p) * GRAO_M <= RAIA_M:
            return "raia", None
        novo = onde_cae(p)
        if novo is None:
            # Non cae en ningún concello, o que case sempre quere dicir que
            # está no mar. E o mar **non está fóra de Galicia** cando o que
            # se rexistra son nomes de lugar: «O Petón de Nois», «O
            # Preverso de Fóra» ou «A Ventoeira» son penedos e marcas de
            # pesca, e a microtoponimia mariña é parte do que se colleitou,
            # non un erro.
            #
            # A primeira versión marcaba 1.022 destes como fóra de Galicia.
            # Dos que 734 estaban a menos dun quilómetro da costa e o máis
            # lonxano a once. Todos lexítimos.
            #
            # Déixase o código declarado, que é o do concello ao que
            # pertence esa costa. Só se marca o que estea absurdamente
            # lonxe, que xa non sería unha marca de pesca senón un erro de
            # coordenada.
            if por_ine[ine].distance(p) * GRAO_M > 25_000:
                pr["lonxe_do_concello"] = round(
                    por_ine[ine].distance(p) * GRAO_M / 1000, 1)
                return "lonxe", None
            return "mar", None
        pr["ine_orixe"] = ine
        pr["ine"] = novo
        return "movido", novo

    conta: Counter = Counter()
    exemplos: list[str] = []

    # ── as capas repartidas nun ficheiro por concello ────────────────────
    #
    # Aquí non abonda con cambiar o campo: o nome do ficheiro é o concello,
    # así que o elemento ten que mudar de ficheiro. Reconstrúense todos.
    for carpeta in POR_CONCELLO:
        d = WEB / carpeta
        if not d.exists():
            continue
        cesta: dict[str, list] = defaultdict(list)
        for g in sorted(d.glob("*.geojson")):
            doc = json.loads(g.read_text(encoding="utf-8"))
            for ft in doc["features"]:
                estado, novo = revisar(ft)
                conta[f"{carpeta}:{estado}"] += 1
                if estado == "movido" and len(exemplos) < 12:
                    exemplos.append(
                        f"{carpeta}: «{(ft['properties'].get('n') or '')[:38]}» "
                        f"{nomes.get(ft['properties']['ine_orixe'], '?')} → "
                        f"{nomes.get(novo, novo)}")
                cesta[ft["properties"].get("ine") or g.stem].append(ft)
        for ine, feats in cesta.items():
            (d / f"{ine}.geojson").write_text(
                json.dumps({"type": "FeatureCollection", "features": feats},
                           ensure_ascii=False, separators=(",", ":")),
                encoding="utf-8")

    # ── as capas nun só ficheiro ─────────────────────────────────────────
    for nome in SOLTAS:
        ruta = WEB / nome
        if not ruta.exists():
            continue
        doc = json.loads(ruta.read_text(encoding="utf-8"))
        for ft in doc["features"]:
            estado, novo = revisar(ft)
            conta[f"{nome[:-8]}:{estado}"] += 1
            if estado == "movido" and len(exemplos) < 12:
                exemplos.append(
                    f"{nome[:-8]}: «{(ft['properties'].get('n') or '')[:38]}» "
                    f"{nomes.get(ft['properties']['ine_orixe'], '?')} → "
                    f"{nomes.get(novo, novo)}")
        ruta.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")),
                        encoding="utf-8")

    movidos = sum(v for k, v in conta.items() if k.endswith(":movido"))
    mar = sum(v for k, v in conta.items() if k.endswith(":mar"))
    fora = sum(v for k, v in conta.items() if k.endswith(":lonxe"))
    raia = sum(v for k, v in conta.items() if k.endswith(":raia"))
    ben = sum(v for k, v in conta.items() if k.endswith(":ben"))

    print(f"  {ben + raia + movidos + mar + fora:,} elementos con coordenada e código")
    print(f"  {raia:,} na raia do seu concello: non se tocan")
    if mar:
        print(f"  {mar:,} no mar: penedos, baixos e marcas de pesca. A "
              f"microtoponimia mariña é dato, non erro.")
    print(f"  {movidos:,} co código corrixido pola xeometría")
    if fora:
        print(f"  {fora:,} a máis de 25 km do seu concello: márcanse para revisar")
    for e in exemplos:
        print(f"      {e}")
    if movidos:
        print("\n  Cada un garda `ine_orixe` co que dicía a fonte, para poder")
        print("  auditalo e para poder avisar a quen publica o catálogo.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
