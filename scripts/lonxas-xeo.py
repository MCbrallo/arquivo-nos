"""
Sitúa no mapa as lonxas de Pesca de Galicia.

O CSV da Consellería do Mar dá o NOME da lonxa e nada máis: nin coordenada
nin código de concello. Situalas require cruzar contra o que si está
xeorreferenciado, e ese cruce é onde estaba o erro que había que corrixir:
un cruce por nome puro metía burbullas en Lugo e Ourense, porque hai un
"Cangas" en Foz e outro no Morrazo, e o do interior gañaba ás veces.

Tres niveis, do máis preciso ao menos, e cada punto di de cal veu:

  1. Nomenclátor de entidades (36.190 núcleos) — posición exacta do núcleo.
  2. Microtoponimia da RAG (538.222 topónimos) — resolve os portos que non
     son entidade de poboación propia: Caión, Malpica, Baldaio, Cabo de
     Cruz. Só se aceptan tipos de asentamento, non "Terras" nin "Augas":
     o "Corme" de tipo Terras está en Pontevedra e non é o porto.
  3. Centroide do concello — posición APROXIMADA, marcada como tal no popup.

Sobre os tres níveis actúan dous filtros que son o que arranxa o erro:
provincia declarada no propio CSV, e distancia real á liña de costa
(extraída da unión dos 313 concellos: TODOS os polígonos, non só o
primeiro do MultiPolygon — quedarse co primeiro daba 4 vértices e tiraba
case todo). O que quede a máis de ~15 km do mar descártase.

O que non casa queda sen punto e dise. Non se inventa unha posición.
"""

from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

from shapely.geometry import MultiPoint, Point, shape
from shapely.ops import unary_union

RAIZ = Path(__file__).resolve().parents[1]
# ── onde vive cada cousa ─────────────────────────────────────────────────
# `WEB / "toponimia"` non devolve o mesmo ca `WEB / "figuras"`: os tres
# grandes viven fóra do que se serve (ver scripts/rutas.py). Isto resólvese
# aquí para que ningún dos cen sitios que usan `WEB / algo` teña que sabelo.
sys.path.insert(0, str(RAIZ / "scripts"))
from rutas import Datos  # noqa: E402
WEB = Datos()

PROV = {"A Coruña": "15", "Lugo": "27", "Ourense": "32", "Pontevedra": "36"}
# Tipos da microtoponimia da RAG que denotan asentamento habitado.
TIPOS_POBOACION = {"Entidades de poboación do nomenclátor", "Entidades Humanas"}
GRAOS_AO_MAR = 0.14  # ~15 km


def norm(t: str) -> str:
    n = unicodedata.normalize("NFKD", str(t)).encode("ascii", "ignore").decode()
    n = n.lower().strip()
    n = re.sub(r"\s*\([^)]*\)", "", n)
    n = re.sub(r"^(coop\.?|cofradia|c\.?p\.?|s\.?c\.?)\s+(de\s+)?", "", n)
    n = re.sub(r"^(ria|rio)\s+(de\s+|do\s+|da\s+)?", "", n)
    n = re.sub(r"^(a|o|as|os)\s+", "", n)
    return " ".join(n.replace("-", " ").split())


def variantes(nome: str) -> list[str]:
    """'Aldán-Hio' ou 'Foz-San Cosme': proba tamén cada parte por separado."""
    saida = [norm(nome)]
    for parte in re.split(r"[-/–]", nome):
        p = norm(parte)
        if p and p not in saida:
            saida.append(p)
    return saida


def liña_de_costa() -> MultiPoint:
    fc = json.loads((WEB / "concellos.geojson").read_text(encoding="utf-8"))
    galicia = unary_union([shape(f["geometry"]) for f in fc["features"]])
    polis = list(galicia.geoms) if galicia.geom_type == "MultiPolygon" else [galicia]
    vertices = [c for p in polis for c in p.exterior.coords]
    # O mar queda ao oeste e ao norte; o resto do perímetro é raia seca.
    costa = [c for c in vertices if c[0] < -7.2 or c[1] > 43.3]
    return MultiPoint(costa[::3])


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    costa = liña_de_costa()

    pesca = json.loads((WEB / "pesca.json").read_text(encoding="utf-8"))
    nomes_buscados = {v for n in pesca["lonxas"] for v in variantes(n)}

    # Nivel 1 — nomenclátor.
    cands: dict[str, list[tuple]] = {}
    for _nome, busca, _ctx, ine, lon, lat in json.loads(
        (WEB / "entidades-indice.json").read_text(encoding="utf-8")
    ):
        cands.setdefault(busca, []).append((ine, lon, lat, 0, "nomenclátor"))

    # Nivel 1b — entidades que CONTEÑEN o nome ("Porto de Corme, O" → Corme).
    contén: dict[str, list[tuple]] = {}
    for _nome, busca, _ctx, ine, lon, lat in json.loads(
        (WEB / "entidades-indice.json").read_text(encoding="utf-8")
    ):
        for b in nomes_buscados:
            if b != busca and re.search(rf"\b{re.escape(b)}\b", busca):
                contén.setdefault(b, []).append((ine, lon, lat, 0, "nomenclátor"))

    # Nivel 2 — microtoponimia da RAG, só tipos de asentamento.
    for f in sorted((WEB / "toponimia").glob("*.geojson")):
        for ft in json.loads(f.read_text(encoding="utf-8"))["features"]:
            pr = ft["properties"]
            if pr.get("t") not in TIPOS_POBOACION:
                continue
            k = norm(pr["n"])
            if k not in nomes_buscados:
                continue
            lon, lat = ft["geometry"]["coordinates"]
            cands.setdefault(k, []).append((f.stem, lon, lat, 0, "toponimia RAG"))

    # Nivel 3 — centroide do concello.
    cent = json.loads((WEB / "centroides.json").read_text(encoding="utf-8"))
    for e in json.loads((WEB / "indice.json").read_text(encoding="utf-8")):
        if e["tipo"] != "concello":
            continue
        c = cent.get(e["uri"])
        if c:
            cands.setdefault(e["busca"], []).append(
                (e["ine"], c["lon"], c["lat"], 1, "centroide do concello")
            )
    for b in nomes_buscados:  # 'Malpica' → 'Malpica de Bergantiños'
        for e in json.loads((WEB / "indice.json").read_text(encoding="utf-8")):
            if e["tipo"] != "concello" or e["busca"] == b:
                continue
            if re.match(rf"^{re.escape(b)}\b", e["busca"]):
                c = cent.get(e["uri"])
                if c:
                    contén.setdefault(b, []).append(
                        (e["ine"], c["lon"], c["lat"], 1, "centroide do concello")
                    )

    feats, sen, usadas = [], [], set()
    for lonxa, d in sorted(pesca["lonxas"].items()):
        prov = PROV.get((d.get("prov") or "").strip())
        escolla = None
        for k in variantes(lonxa):
            for fonte in (cands, contén):
                ops = fonte.get(k, [])
                if prov:
                    ops = [o for o in ops if o[0].startswith(prov)] or ops
                preto = [(o, Point(o[1], o[2]).distance(costa)) for o in ops]
                preto = [(o, dd) for o, dd in preto if dd < GRAOS_AO_MAR]
                if preto:
                    preto.sort(key=lambda x: (x[0][3], x[1]))
                    escolla = preto[0][0]
                    break
            if escolla:
                break
        if not escolla:
            sen.append(lonxa)
            continue

        ine, lon, lat, aprox, orixe = escolla
        while (round(lon, 5), round(lat, 5)) in usadas:  # dous puntos non se pisan
            lon += 0.004
        usadas.add((round(lon, 5), round(lat, 5)))

        anos = sorted(int(a) for a in d["serie"])
        ult, pri = str(anos[-1]), str(anos[0])
        feats.append({
            "type": "Feature",
            "properties": {
                "n": lonxa, "prov": d.get("prov"), "zona": d.get("zona"), "ine": ine,
                "aprox": bool(aprox), "orixe": orixe,
                "kg": d["serie"][ult]["kg"], "eur": d["serie"][ult]["eur"], "ano": anos[-1],
                "kg0": d["serie"][pri]["kg"], "ano0": anos[0],
            },
            "geometry": {"type": "Point", "coordinates": [round(lon, 5), round(lat, 5)]},
        })

    (WEB / "lonxas.geojson").write_text(
        json.dumps({"type": "FeatureCollection", "features": feats}, ensure_ascii=False),
        encoding="utf-8",
    )

    por_orixe: dict[str, int] = {}
    for f in feats:
        por_orixe[f["properties"]["orixe"]] = por_orixe.get(f["properties"]["orixe"], 0) + 1
    kg = sum(f["properties"]["kg"] for f in feats)
    total_kg = sum(
        d["serie"][str(max(int(a) for a in d["serie"]))]["kg"]
        for d in pesca["lonxas"].values()
    )
    print(f"situadas: {len(feats)}/{len(pesca['lonxas'])}")
    for o, n in sorted(por_orixe.items(), key=lambda x: -x[1]):
        print(f"    {n:3} · {o}")
    print(f"quilos cubertos: {kg:,.0f} de {total_kg:,.0f} ({kg / total_kg:.1%})")
    print("sen situar:", sen or "ningunha")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
