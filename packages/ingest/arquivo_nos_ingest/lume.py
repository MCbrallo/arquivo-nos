"""
MEMORIA DO LUME — perímetros de incendios forestais.

SIRFOG publica os perímetros reais das campañas 2020-2021: 4.376 lumes con
data e superficie. Isto NON é unha detección satelital nin unha estimación:
é o perímetro oficial da Consellería do Medio Rural. §15 esixe distinguir
sempre unhas cousas das outras, e por iso a orixe viaxa con cada polígono.

O servizo non trae o concello: derívase cun cruce espacial do centroide de
cada lume contra as xeometrías do Place Registry. Un lume pode tocar varios
concellos; o centroide asigna un só, e o resumo dío explicitamente.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path

import httpx
from shapely.geometry import mapping, shape
from shapely.strtree import STRtree

from .fontes import RexistroFontes, fonte_utilizable

FONTE_ID = "sirfog-incendios"
UA = "ArquivoNos/0.1 (proxecto de memoria territorial de Galicia; contacto: https://arquivonos.com)"
TOL = 0.0002        # ~17 m: conserva a forma do lume sen pesar
ESPERADO = 4376


def _concellos(raiz: Path) -> tuple[STRtree, list[str], list]:
    base = raiz / "data" / "bronze" / "ideg-limites-administrativos"
    lotes = sorted(p for p in base.glob("*") if p.is_dir() and not p.name.endswith("-puntos"))
    fc = json.loads((lotes[-1] / "concellos.geojson").read_text(encoding="utf-8"))
    xeoms, ines = [], []
    for f in fc["features"]:
        xeoms.append(shape(f["geometry"]))
        ines.append(f"{int(f['properties']['CODCONC']):05d}")
    return STRtree(xeoms), ines, xeoms


def _ano(data: str | None) -> int | None:
    """
    DATA vén como DD/MM/AAAA... agás 1.899 filas de 2022 que veñen DD/MM/AA.
    A mestura descubriuse na primeira ingesta: o "max" textual do servizo
    ("31/12/2021") agochaba os anos de dous díxitos, que ordenan antes.
    """
    try:
        ano = int((data or "").split("/")[-1])
    except ValueError:
        return None
    if ano < 100:
        ano += 2000
    return ano


def ingerir_lume(raiz: Path, rexistro: RexistroFontes | None = None) -> dict:
    rexistro = rexistro or RexistroFontes.cargar()
    fonte = rexistro[FONTE_ID]
    fonte_utilizable(fonte)

    base = fonte.endpoint
    assert base
    instante = dt.datetime.now(dt.timezone.utc)
    destino = raiz / "data" / "bronze" / fonte.id / instante.strftime("%Y-%m-%dT%H%M%SZ")
    destino.mkdir(parents=True, exist_ok=True)

    features: list[dict] = []
    peticions: list[dict] = []
    offset = 0
    with httpx.Client(timeout=300.0, headers={"User-Agent": UA}) as c:
        while True:
            r = c.get(f"{base}/0/query", params={
                "where": "1=1",
                "outFields": "CODIGO,SUPERFICIE,DATA",
                "outSR": "4326",
                "f": "geojson",
                "resultOffset": offset,
                "resultRecordCount": 2000,
            })
            r.raise_for_status()
            doc = json.loads(r.content.decode("utf-8"))
            (destino / f"paxina-{offset // 2000}.geojson").write_bytes(r.content)
            peticions.append({
                "url": str(r.url), "http": r.status_code, "bytes": len(r.content),
                "sha256": hashlib.sha256(r.content).hexdigest(),
            })
            lote = doc.get("features", [])
            features.extend(lote)
            if len(lote) < 2000:
                break
            # Avánzase polo que DEVOLVE o servizo, non polo que se lle
            # pediu. Cando o ArcGIS do IDEG topa a resposta por debaixo do
            # que se lle pide (fai transferLimit e devolve 1.000 cando lle
            # pides 2.000), sumar o tamaño pedido salta rexistros sen
            # avisar. Xa custou 174.000 parcelas de viñedo, e o peor foi
            # que non deu erro: deu menos dato con cara de estar completo.
            offset += len(lote)
            if offset > 40_000:
                raise RuntimeError("Paxinación desbocada en SIRFOG")

    if len(features) != ESPERADO:
        raise RuntimeError(
            f"SIRFOG devolveu {len(features)} lumes e esperabamos {ESPERADO}. "
            "Cambiou a campaña publicada: revisar antes de promover."
        )

    arbore, ines, _ = _concellos(raiz)

    saida: list[dict] = []
    resumo: dict[str, dict] = {}
    anos: set[int] = set()
    for f in features:
        g = f.get("geometry")
        if not g:
            continue
        xeom = shape(g)
        if not xeom.is_valid:
            xeom = xeom.buffer(0)
        p = f.get("properties") or {}
        ano = _ano(p.get("DATA"))
        if ano:
            anos.add(ano)
        ha = round(float(p.get("SUPERFICIE") or 0), 2)

        idx = arbore.query(xeom.centroid, predicate="within")
        ine = ines[idx[0]] if len(idx) else None
        if ine:
            r = resumo.setdefault(ine, {"n": 0, "ha": 0.0})
            r["n"] += 1
            r["ha"] = round(r["ha"] + ha, 2)

        simple = xeom.simplify(TOL, preserve_topology=True)
        saida.append({
            "type": "Feature",
            "properties": {"c": p.get("CODIGO"), "a": ano, "ha": ha,
                           "d": p.get("DATA"), "ine": ine},
            "geometry": mapping(simple if not simple.is_empty else xeom),
        })

    web = raiz / "apps" / "web" / "public" / "datos"
    web.mkdir(parents=True, exist_ok=True)
    ruta = web / "lume.geojson"
    ruta.write_text(
        json.dumps({"type": "FeatureCollection", "features": saida}, ensure_ascii=False),
        encoding="utf-8",
    )
    (web / "lume-resumo.json").write_text(
        json.dumps({
            "actualizado": instante.date().isoformat(),
            "fonte": "SIRFOG · Consellería do Medio Rural · Xunta de Galicia",
            "atribucion": fonte.licenza.atribucion_obrigatoria,
            "licenza": fonte.licenza.id,
            "clase_evidencia": "dato_oficial",
            "nota": "Perímetros oficiais das campañas; o concello asígnase polo "
                    "centroide, así que un lume que toque varios cóntase nun só.",
            "anos": sorted(anos),
            "total": {"n": len(saida),
                      "ha": round(sum(f["properties"]["ha"] for f in saida), 1)},
            "por_concello": dict(sorted(resumo.items())),
        }, ensure_ascii=False),
        encoding="utf-8",
    )

    manifesto = {
        "fonte": fonte.id,
        "ingerido_o": instante.isoformat(timespec="seconds"),
        "lumes": len(saida),
        "anos": sorted(anos),
        "ha_totais": round(sum(f["properties"]["ha"] for f in saida), 1),
        "concellos_afectados": len(resumo),
        "silver_kb": ruta.stat().st_size // 1024,
        "peticions": peticions,
    }
    (destino / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return manifesto
