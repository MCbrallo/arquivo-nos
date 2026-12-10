"""
Capa silver: normaliza bronze e prepara os produtos que consome a interface.

Bronze son 80 MB de xeometría a máxima resolución. Iso non se lle manda a un
navegador (§24: nunca descargar datasets completos ao cliente). Aquí
xenéranse tres cousas distintas, cada unha co seu propósito:

  concellos.geojson   simplificado, para pintar Galicia enteira
  parroquias/NNNNN    un ficheiro por concello, cargado só ao entrar nel
  indice.json         nomes e códigos para o buscador, sen xeometría

A simplificación NUNCA toca bronze. Bronze é inmutable (ADR-0008).
"""

from __future__ import annotations

import json
import unicodedata
from dataclasses import dataclass
from pathlib import Path

from shapely.geometry import mapping, shape
from shapely.ops import unary_union

from .ids import slug

# Tolerancias en graos. Escollidas para que a costa galega siga sendo
# recoñecible: as rías son o trazo máis característico do territorio e unha
# simplificación agresiva convérteas nunha liña recta.
TOL_CONCELLO = 0.0006     # ~50 m
TOL_PARROQUIA = 0.00025   # ~20 m


@dataclass
class Resumo:
    ficheiro: str
    entidades: int
    kb: int
    reducion: str


def _normaliza_busca(texto: str) -> str:
    """Forma comparable para o buscador: sen acentos, sen artigo inicial."""
    base = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower()
    for artigo in ("a ", "o ", "as ", "os "):
        if base.startswith(artigo):
            base = base[len(artigo):]
            break
    return base.strip()


def _simplifica(feature: dict, tol: float) -> dict | None:
    g = feature.get("geometry")
    if not g:
        return None
    try:
        xeom = shape(g)
        if not xeom.is_valid:
            xeom = xeom.buffer(0)
        simple = xeom.simplify(tol, preserve_topology=True)
        if simple.is_empty:
            # Se a simplificación baleira a xeometría, quédase a orixinal:
            # perder unha illa pequena é peor que gardar uns kilobytes.
            simple = xeom
        return {
            "type": "Feature",
            "properties": feature["properties"],
            "geometry": mapping(simple),
        }
    except Exception:
        return None


def _punto_etiqueta(feature: dict) -> dict:
    """
    Punto onde colocar o nome dun lugar.

    Tómase a parte de maior área e o seu `representative_point`, que a
    diferenza do centroide sempre cae DENTRO da xeometría: o centroide dun
    concello con forma de ferradura, ou dunha ría, cae na auga.
    """
    g = shape(feature["geometry"])
    maior = max(g.geoms, key=lambda x: x.area) if g.geom_type == "MultiPolygon" else g
    pt = maior.representative_point()
    return {
        "type": "Feature",
        "properties": dict(feature["properties"]),
        "geometry": {"type": "Point", "coordinates": [round(pt.x, 5), round(pt.y, 5)]},
    }


def _lote_mais_recente(raiz: Path) -> Path:
    base = raiz / "data" / "bronze" / "ideg-limites-administrativos"
    lotes = sorted(p for p in base.glob("*") if p.is_dir())
    if not lotes:
        raise FileNotFoundError(
            "Non hai ningunha ingesta en bronze. Executa antes: arquivo-nos lugares ingerir"
        )
    return lotes[-1]


def _le(lote: Path, nome: str) -> list[dict]:
    return json.loads((lote / f"{nome}.geojson").read_text(encoding="utf-8"))["features"]


def construir(raiz: Path) -> list[Resumo]:
    lote = _lote_mais_recente(raiz)
    destino = raiz / "apps" / "web" / "public" / "datos"
    (destino / "parroquias").mkdir(parents=True, exist_ok=True)
    resumos: list[Resumo] = []

    # --- Concellos ---------------------------------------------------------
    concellos = _le(lote, "concellos")
    orixinal_kb = (lote / "concellos.geojson").stat().st_size // 1024
    simples = []
    for f in concellos:
        p = f["properties"]
        s = _simplifica(f, TOL_CONCELLO)
        if not s:
            continue
        s["properties"] = {
            "uri": p["_gal_uri"],
            "n": p["NAMEUNIT"],
            "ine": f"{int(p['CODCONC']):05d}",
            "provincia": p["PROVINCIA"],
            "capital": p["NOMECAPITA"],
            "nuts3": (p.get("CODNUT3") or "").strip(),
        }
        simples.append(s)

    ruta = destino / "concellos.geojson"
    ruta.write_text(
        json.dumps({"type": "FeatureCollection", "features": simples}, ensure_ascii=False),
        encoding="utf-8",
    )
    kb = ruta.stat().st_size // 1024
    resumos.append(
        Resumo("concellos.geojson", len(simples), kb, f"{orixinal_kb} → {kb} KB")
    )

    # Un punto de etiqueta por concello, pola mesma razón ca nas parroquias:
    # etiquetar un polígono fai que MapLibre repita o nome en cada parte, e
    # media Galicia é costa con illotes.
    ruta = destino / "concellos-etiquetas.geojson"
    ruta.write_text(
        json.dumps(
            {"type": "FeatureCollection", "features": [_punto_etiqueta(f) for f in simples]},
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    resumos.append(
        Resumo("concellos-etiquetas.geojson", len(simples), ruta.stat().st_size // 1024, "")
    )

    # --- Parroquias, un ficheiro por concello ------------------------------
    parroquias = _le(lote, "parroquias")
    por_concello: dict[str, list[dict]] = {}
    for f in parroquias:
        p = f["properties"]
        s = _simplifica(f, TOL_PARROQUIA)
        if not s:
            continue
        ine = f"{int(float(p['CODCONC'])):05d}"
        s["properties"] = {
            "uri": p["_gal_uri"],
            "n": p["PARROQUIA"],
            "concello": p["CONCELLO"],
            "ine_concello": ine,
            "codigo": f"{int(float(p['CODPARRO'])):07d}",
        }
        por_concello.setdefault(ine, []).append(s)

    # Un punto de etiqueta por parroquia, non un por parte da xeometría.
    # Sen isto, unha parroquia costeira como O Hío (Santo André), cuxa
    # xeometría inclúe unha ducia de illotes, aparece etiquetada unha vez por
    # illote e o mapa vólvese ilexible.
    (destino / "etiquetas").mkdir(parents=True, exist_ok=True)

    total_kb = 0
    for ine, feats in por_concello.items():
        r = destino / "parroquias" / f"{ine}.geojson"
        r.write_text(
            json.dumps({"type": "FeatureCollection", "features": feats}, ensure_ascii=False),
            encoding="utf-8",
        )
        total_kb += r.stat().st_size // 1024

        puntos = []
        for f in feats:
            g = shape(f["geometry"])
            # A parte maior manda: o punto ten que caer na terra principal,
            # non nun illote. representative_point() garante que quede dentro.
            maior = max(g.geoms, key=lambda x: x.area) if g.geom_type == "MultiPolygon" else g
            pt = maior.representative_point()
            puntos.append({
                "type": "Feature",
                "properties": {"n": f["properties"]["n"], "uri": f["properties"]["uri"]},
                "geometry": {"type": "Point", "coordinates": [round(pt.x, 5), round(pt.y, 5)]},
            })
        (destino / "etiquetas" / f"{ine}.geojson").write_text(
            json.dumps({"type": "FeatureCollection", "features": puntos}, ensure_ascii=False),
            encoding="utf-8",
        )
    resumos.append(
        Resumo(
            f"parroquias/*.geojson ({len(por_concello)} ficheiros)",
            len(parroquias),
            total_kb,
            f"media {total_kb // max(len(por_concello), 1)} KB por concello",
        )
    )

    # --- Índice de busca (sen xeometría) -----------------------------------
    # §4.1: o buscador ten que resolver concellos, parroquias e comarcas. Vai
    # enteiro ao cliente porque son só nomes: pesa menos que unha fotografía.
    entradas = []
    for f in simples:
        p = f["properties"]
        entradas.append({
            "uri": p["uri"], "tipo": "concello", "n": p["n"],
            "busca": _normaliza_busca(p["n"]),
            "contexto": p["provincia"], "ine": p["ine"],
        })
    for ine, feats in por_concello.items():
        for f in feats:
            p = f["properties"]
            entradas.append({
                "uri": p["uri"], "tipo": "parroquia", "n": p["n"],
                "busca": _normaliza_busca(p["n"]),
                "contexto": p["concello"], "ine": ine,
            })
    for f in _le(lote, "comarcas"):
        p = f["properties"]
        entradas.append({
            "uri": p["_gal_uri"], "tipo": "comarca", "n": p["COMARCA"],
            "busca": _normaliza_busca(p["COMARCA"]),
            "contexto": "comarca", "ine": None,
        })

    ruta = destino / "indice.json"
    ruta.write_text(json.dumps(entradas, ensure_ascii=False), encoding="utf-8")
    resumos.append(
        Resumo("indice.json", len(entradas), ruta.stat().st_size // 1024, "sen xeometría")
    )

    # --- Centroides, para voar a un lugar sen cargar a súa xeometría -------
    centroides = {}
    for f in simples:
        c = shape(f["geometry"]).centroid
        b = shape(f["geometry"]).bounds
        centroides[f["properties"]["uri"]] = {
            "lon": round(c.x, 5), "lat": round(c.y, 5),
            "bbox": [round(v, 5) for v in b],
        }
    for ine, feats in por_concello.items():
        for f in feats:
            g = shape(f["geometry"])
            c = g.centroid
            centroides[f["properties"]["uri"]] = {
                "lon": round(c.x, 5), "lat": round(c.y, 5),
                "bbox": [round(v, 5) for v in g.bounds],
            }
    for f in _le(lote, "comarcas"):
        g = shape(f["geometry"])
        c = g.centroid
        centroides[f["properties"]["_gal_uri"]] = {
            "lon": round(c.x, 5), "lat": round(c.y, 5),
            "bbox": [round(v, 5) for v in g.bounds],
        }
    ruta = destino / "centroides.json"
    ruta.write_text(json.dumps(centroides, ensure_ascii=False), encoding="utf-8")
    resumos.append(
        Resumo("centroides.json", len(centroides), ruta.stat().st_size // 1024, "")
    )

    return resumos
