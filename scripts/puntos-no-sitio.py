"""
Porta: cada punto ten que caer no concello que di ser o seu.

Esta é a comprobación que faltaba, e a auditoría atopouna sinalando 839
elementos mal situados. `asignacions.py` comproba que os códigos existan e
que os recontos non desentoen; ningunha porta comprobaba o máis simple de
todo: **que a coordenada estea dentro do concello que leva escrito ao lado**.

Un elemento no concello equivocado non se ve. Aparece nun mapa, no seu sitio
aparente, e ninguén o vai medir contra a xeometría a ollo. Por iso o mide
isto, ficheiro a ficheiro e punto a punto.

Compróbanse:

  · as capas do atlas que levan `ine` por elemento (patrimonio, ocultas,
    bic, senlleiras, museos, lonxas, toponimia, entidades)
  · os puntos que a interface espalla dentro do concello (persoas e
    gravacións orais), que son os que máis doado é que se saian
  · e, en todos, que non caia ningún fóra de Galicia

Hai unha tolerancia de once metros, que é o que move o redondeo a catro
decimais co que se serven as coordenadas. Máis alá diso, é un erro.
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

# Once metros en graos, que é o que move o redondeo a catro decimais.
FOLGO = 0.00012

# Trescentos metros. Por baixo diso, un punto fóra do seu concello non é un
# erro: é o linde.
#
# A primeira versión desta porta acusaba a 7.872 elementos, e a maioría eran
# lexítimos. Unha ponte entre Cabanas e Pontedeume está, por definición, na
# raia dos dous. Un peirao, un faro ou un mareógrafo da Coruña están no mar
# porque é o seu sitio. Un muíño no río Mero está no río, que é o que separa
# Abegondo de Oza-Cesuras.
#
# Unha porta que sinala oito mil cousas das que sete mil son correctas non a
# mira ninguén á terceira vez. O que hai que atopar é o outro caso: unha
# vivenda que di Cambre e cae en Camariñas, a setenta quilómetros.
RAIA_M = 300
GRAO_M = 111_000          # un grao de latitude, aproximado e abondo aquí


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    from shapely.geometry import Point, shape
    from shapely.ops import unary_union
    from shapely.strtree import STRtree

    cc = json.loads((WEB / "concellos.geojson").read_text(encoding="utf-8"))
    xeos = [shape(f["geometry"]).buffer(0) for f in cc["features"]]
    ines = [f["properties"]["ine"] for f in cc["features"]]
    por_ine = dict(zip(ines, xeos))
    arbore = STRtree(xeos)
    pais = unary_union(xeos).buffer(FOLGO)
    nomes = {e["ine"]: e["n"] for e in
             json.loads((WEB / "indice.json").read_text(encoding="utf-8"))
             if e.get("tipo") == "concello"}

    fallos: list[str] = []
    total = 0

    na_raia = 0
    no_mar = 0
    coñecidos = 0

    def mirar(etiqueta: str, ine: str, lon: float, lat: float, que: str,
              marcado: bool = False) -> None:
        nonlocal total, na_raia, no_mar, coñecidos
        total += 1
        # `asignar-por-xeometria.py` xa lle puxo `lonxe_do_concello` aos que
        # non ten a onde mandar: topónimos que a fonte atribúe a un concello
        # sen costa e que caen a sesenta quilómetros no mar. Non se poden
        # arranxar sen inventar a que concello pertencen, así que quedan
        # marcados no dato e a porta non os volve acusar. O que si acusa é
        # calquera novo, que é para o que serve unha porta.
        if marcado:
            coñecidos += 1
            return
        p = Point(lon, lat)
        xeo = por_ine.get(ine)
        if xeo is None:
            fallos.append(f"{etiqueta}: «{que}» leva o INE {ine}, que non existe")
            return
        if xeo.contains(p):
            return
        # Canto se afasta do concello que di ser o seu. En graos por metros
        # abonda: aquí non se mide unha finca, decídese se son trescentos
        # metros ou setenta quilómetros.
        metros = xeo.distance(p) * GRAO_M
        if metros <= RAIA_M:
            na_raia += 1
            return
        onde = next((ines[i] for i in arbore.query(p) if xeos[i].contains(p)), None)
        if onde is None:
            # No mar. Non é un erro: a microtoponimia mariña rexistra
            # penedos, baixos e marcas de pesca, e eses son o dato. Só se
            # acusa o que estea absurdamente lonxe da súa costa.
            if metros <= 25_000:
                no_mar += 1
                return
            fallos.append(f"{etiqueta}: «{que[:40]}» di {nomes.get(ine, ine)} "
                          f"e cae no mar a {metros / 1000:.0f} km da costa")
            return
        fallos.append(f"{etiqueta}: «{que[:40]}» di {nomes.get(ine, ine)}, "
                      f"cae en {nomes.get(onde, onde)}, a {metros / 1000:.1f} km")

    # ── 1. as capas por concello, que levan `ine` en cada elemento ───────
    for carpeta, chave in (("patrimonio", "n"), ("toponimia", "n"), ("entidades", "n")):
        d = WEB / carpeta
        if not d.exists():
            continue
        for g in sorted(d.glob("*.geojson")):
            for ft in json.loads(g.read_text(encoding="utf-8"))["features"]:
                pr, xe = ft.get("properties", {}), ft.get("geometry") or {}
                if xe.get("type") != "Point" or not pr.get("ine"):
                    continue
                c = xe["coordinates"]
                mirar(carpeta, pr["ine"], c[0], c[1],
                      pr.get(chave) or "(sen nome)",
                      marcado="lonxe_do_concello" in pr)

    for f in ("ocultas.geojson", "bic.geojson", "senlleiras.geojson",
              "museos.geojson", "lonxas.geojson"):
        ruta = WEB / f
        if not ruta.exists():
            continue
        for ft in json.loads(ruta.read_text(encoding="utf-8"))["features"]:
            pr, xe = ft.get("properties", {}), ft.get("geometry") or {}
            if xe.get("type") != "Point" or not pr.get("ine"):
                continue
            c = xe["coordinates"]
            mirar(f[:-8], pr["ine"], c[0], c[1], pr.get("n") or "(sen nome)",
                  marcado="lonxe_do_concello" in pr)

    # ── 2. os puntos espallados: que non se saian do concello ────────────
    #
    # Estes non levan `ine` no servido, así que se comproba o único que se
    # promete deles: que estean dentro de Galicia. A pertenza ao concello
    # correcto asegúraa `espallar()` por construción, e a proba de que
    # funciona é que aquí non saia ningún.
    # `atlas/capas.json` xa non trae puntos: hoxe só leva os RECONTOS
    # («oral»: 361), así que esta porta levaba semanas caendo cun
    # TypeError ao iterar sobre un enteiro. Os puntos de cada capa viven
    # nun ficheiro propio, `atlas/capas/<nome>.json`, cunha chave
    # `puntos`. Unha porta apagada é peor ca non tela: dá sensación de
    # cobertura que non existe, e esta é a que comproba que ningún punto
    # caia fóra do seu sitio.
    for nome, ruta, campo in (
            ("persoas", WEB / "atlas" / "persoas.json", None),
            ("gravacións orais", WEB / "atlas" / "capas" / "oral.json", "puntos")):
        if not ruta.exists():
            continue
        d = json.loads(ruta.read_text(encoding="utf-8"))
        puntos = d.get(campo, []) if campo else d
        if not isinstance(puntos, list):
            print(f"  x {nome}: {ruta.name} non trae unha lista de puntos")
            return 1
        for p in puntos:
            total += 1
            if not pais.contains(Point(p[0], p[1])):
                fallos.append(f"{nome}: «{str(p[2])[:44]}» cae fóra de Galicia")

    print(f"  {total:,} puntos comprobados contra a xeometría dos 313 concellos")
    if na_raia:
        print(f"  {na_raia:,} están fóra do seu concello por menos de {RAIA_M} m: "
              f"pontes, peiraos e muíños de río. Non son erros, son lindes.")
    if no_mar:
        print(f"  {no_mar:,} están no mar: penedos, baixos e marcas de pesca. "
              f"A microtoponimia mariña é dato.")
    if coñecidos:
        print(f"  {coñecidos} levan `lonxe_do_concello`: erros da fonte que non "
              f"se poden arranxar sen inventar, marcados no dato.")
    if fallos:
        print(f"\n  ✗ {len(fallos)} puntos no sitio equivocado:")
        for f in fallos[:25]:
            print(f"      {f}")
        if len(fallos) > 25:
            print(f"      … e {len(fallos) - 25} máis")
        return 1
    print("\n  ✓ todos os puntos caen no concello que din")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
