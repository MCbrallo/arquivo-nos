"""
Dálle a todas as capas o mesmo vocabulario e átaas a un lugar.

O problema que resolve non se ve mirando unha capa soa: vese ao intentar
escribir un compoñente que sirva para todas. Hoxe hai cinco maneiras de
dicir "concello" (`ine`, `co`, `ine_concello`, `concello`, e nada), dúas de
dicir "nome" (`n`, `nome`) e catro de dicir "tipo" (`t`, `c`, `cat`,
`clase`). Cada capa nova obriga a escribir o seu popup a man, e por iso
`page.tsx` leva 1.612 liñas.

Peor: 1.634 elementos que o mapa debuxa —museos, pombais, árbores
senlleiras— non se poden unir a un concello. `ocultas` e `senlleiras` traen
o NOME do concello en texto, non o código, e unir por nome é o que meteu
lonxas en Lugo (ADR-0037). `museos` non trae nin iso.

Este guión fai dúas cousas:

1. **Ata cada elemento ao seu lugar pola xeometría, non polo nome.** Punto
   dentro de polígono contra os 313 concellos. Un punto está onde está;
   non hai homónimos que valgan.
2. **Impón un vocabulario único**: `n` nome · `d` descrición · `t` tipo ·
   `ine` concello · `pa` parroquia. O que é propio de cada capa (a altura
   dunha árbore, os quilos dunha lonxa) queda como está.

As liñas e polígonos que atravesan varios concellos (os Camiños) levan
`ines`, en plural, porque un Camiño non está nun concello: pasa por trinta.

    python scripts/normalizar.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from shapely.geometry import shape
from shapely.prepared import prep
from shapely.strtree import STRtree

RAIZ = Path(__file__).resolve().parents[1]
# ── onde vive cada cousa ─────────────────────────────────────────────────
# `WEB / "toponimia"` non devolve o mesmo ca `WEB / "figuras"`: os tres
# grandes viven fóra do que se serve (ver scripts/rutas.py). Isto resólvese
# aquí para que ningún dos cen sitios que usan `WEB / algo` teña que sabelo.
sys.path.insert(0, str(RAIZ / "scripts"))
from rutas import Datos  # noqa: E402
WEB = Datos()

# Vocabulario canónico. A esquerda o que se atopa; á dereita o que queda.
#
# `co` e `concello` TÍRANSE. Antes conservábanse como `concello_nome`, e o
# resultado era o nome do concello escrito dúas veces en 1.528 elementos: 43 kB
# de peso e, peor, unha segunda verdade que acaba diverxendo do índice. O nome
# sae do `ine`, que é o que manda. Se isto volve, a porta de asignacións
# (scripts/asignacions.py) párao.
RENOMES = {
    "nome": "n",
    "parroquia": "pa",
    "ine_concello": "ine",
}
# O que se descarta, e por que, para que ninguén o «recupere» sen pensalo.
DESCARTES = {
    "co": "duplicaba o nome do concello, que xa se deduce do «ine»",
    "concello": "idem",
    # E o propio `concello_nome`, que é o nome que se lle puxera ao
    # duplicado antes de decidir tiralo. Quedou vivo en 3.785 parroquias
    # porque a porta que o vixiaba só miraba os corenta primeiros ficheiros
    # do primeiro nivel e os ficheiros por concello nunca chegaban a ela.
    "concello_nome": "idem, e é o nome vello do duplicado",
}
RENOMES.update({
    "cat": "t",
    "clase": "t",
    "c": "t",
})

# Capas ás que se lles aplica, e se levan `ine` (punto) ou `ines` (percorrido).
CAPAS_PUNTO = [
    "bic.geojson", "eventos.geojson", "lonxas.geojson", "museos.geojson",
    "ocultas.geojson", "senlleiras.geojson",
]
CAPAS_PERCORRIDO = ["caminos.geojson"]
# `concellos` e `parroquias` son o propio esqueleto territorial: renoméanse
# para falar a mesma lingua, pero non se lles asigna nada.
CAPAS_SO_RENOME = [
    "concellos.geojson", "concellos-etiquetas.geojson",
]
DIRS_SO_RENOME = ["parroquias", "etiquetas", "patrimonio", "toponimia", "entidades"]


def cargar_concellos() -> tuple[STRtree, list, list[str]]:
    doc = json.loads((WEB / "concellos.geojson").read_text(encoding="utf-8"))
    xeos, inases = [], []
    for f in doc["features"]:
        xeos.append(shape(f["geometry"]))
        inases.append(f["properties"]["ine"])
    return STRtree(xeos), [prep(x) for x in xeos], inases


def renomear(props: dict) -> dict:
    saida = {}
    for k, v in props.items():
        if k in DESCARTES:
            continue          # non se renomea: tírase, e DESCARTES di por que
        destino = RENOMES.get(k, k)
        # Non se pisa un campo que xa existe co bo nome.
        if destino in saida and saida[destino]:
            destino = k
        saida[destino] = v
    return saida


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    arbore, preparados, inases = cargar_concellos()

    def concello_do_punto(xeo) -> str | None:
        p = xeo.representative_point() if xeo.geom_type != "Point" else xeo
        for i in arbore.query(p):
            if preparados[i].contains(p):
                return inases[i]
        # Fóra de todos os polígonos (illas, erro de dixitalización, costa):
        # asígnase o máis próximo se está a menos de ~1 km, e non máis.
        candidatos = arbore.query(p.buffer(0.01))
        if len(candidatos):
            i = min(candidatos, key=lambda j: arbore.geometries.take(j).distance(p))
            if arbore.geometries.take(i).distance(p) < 0.01:
                return inases[i]
        return None

    total_atados = total_sen = 0

    for nome in CAPAS_PUNTO:
        ruta = WEB / nome
        doc = json.loads(ruta.read_text(encoding="utf-8"))
        atados = sen = xa = 0
        for f in doc["features"]:
            f["properties"] = renomear(f["properties"])
            if f["properties"].get("ine"):
                xa += 1
                continue
            ine = concello_do_punto(shape(f["geometry"])) if f.get("geometry") else None
            if ine:
                f["properties"]["ine"] = ine
                atados += 1
            else:
                sen += 1
        ruta.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")),
                        encoding="utf-8")
        total_atados += atados
        total_sen += sen
        print(f"  {nome:30} {len(doc['features']):>5} · xa tiñan {xa:>4} · "
              f"atados agora {atados:>4} · sen lugar {sen}")

    for nome in CAPAS_PERCORRIDO:
        ruta = WEB / nome
        doc = json.loads(ruta.read_text(encoding="utf-8"))
        for f in doc["features"]:
            f["properties"] = renomear(f["properties"])
            xeo = shape(f["geometry"])
            tocados = sorted({
                inases[i] for i in arbore.query(xeo)
                if preparados[i].intersects(xeo)
            })
            f["properties"]["ines"] = tocados
        ruta.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")),
                        encoding="utf-8")
        medio = sum(len(f["properties"]["ines"]) for f in doc["features"]) / max(len(doc["features"]), 1)
        print(f"  {nome:30} {len(doc['features']):>5} percorridos · "
              f"pasan por {medio:.0f} concellos de media")

    for nome in CAPAS_SO_RENOME:
        ruta = WEB / nome
        doc = json.loads(ruta.read_text(encoding="utf-8"))
        for f in doc["features"]:
            f["properties"] = renomear(f["properties"])
        ruta.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")),
                        encoding="utf-8")
        print(f"  {nome:30} {len(doc['features']):>5} · vocabulario unificado")

    for d in DIRS_SO_RENOME:
        n = 0
        for ruta in sorted((WEB / d).glob("*.geojson")):
            doc = json.loads(ruta.read_text(encoding="utf-8"))
            for f in doc["features"]:
                f["properties"] = renomear(f["properties"])
                # O ficheiro chámase polo INE: o dato pode levalo dentro.
                f["properties"].setdefault("ine", ruta.stem)
            ruta.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")),
                            encoding="utf-8")
            n += len(doc["features"])
        print(f"  {d + '/':30} {n:>6} · vocabulario unificado e `ine` posto")

    print(f"\n  atados a un concello pola xeometría: {total_atados:,}")
    if total_sen:
        print(f"  sen lugar asignable: {total_sen} (déixanse sen `ine`, non se inventan)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
