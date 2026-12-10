"""
MEMORIA DO LUME — áreas queimadas por DETECCIÓN SATELITAL (EFFIS, 2016-hoxe).

Complementa os perímetros oficiais de SIRFOG (2020-2022): EFFIS engade
2016-2019 e 2023-hoxe. O proxecto esixe non mesturar nunca as dúas
clases: isto é cartografía derivada de MODIS a 250 m, non un perímetro
oficial. A distinción viaxa nos datos (`clase: deteccion_satelital`), na
lenda e no estilo do mapa.

Receitas do servizo descubertas probando (2026-07-29):
  · WFS 2.0 con bbox en ORDE LAT,LON (a orde lon,lat devolve 0 resultados)
  · outputFormat=geojson funciona; application/json dá 502
  · sortby non é fiable; a orde calcúlase en local
  · o servidor devolve ~326 features por páxina aínda pedindo 500
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import time
from pathlib import Path

import httpx
from shapely.geometry import mapping, shape
from shapely.strtree import STRtree

from .fontes import RexistroFontes, fonte_utilizable
from .lume import _concellos

FONTE_ID = "effis-wms"
UA = "ArquivoNos/0.1 (proxecto de memoria territorial de Galicia; contacto: https://arquivonos.com)"
BBOX_LATLON = "41.79,-9.32,43.80,-6.72"
TOL = 0.0005          # MODIS é groso de seu: simplificación máis agresiva
PAUSA_S = 1.0


def ingerir_effis(raiz: Path, rexistro: RexistroFontes | None = None) -> dict:
    rexistro = rexistro or RexistroFontes.cargar()
    fonte = rexistro[FONTE_ID]
    fonte_utilizable(fonte)

    instante = dt.datetime.now(dt.timezone.utc)
    destino = raiz / "data" / "bronze" / "effis-ba" / instante.strftime("%Y-%m-%dT%H%M%SZ")
    destino.mkdir(parents=True, exist_ok=True)

    # A paxinación deste MapServer NON é estable (sortby non funciona): as
    # páxinas poden repetir features, e pasado o final devolve 500 en lugar
    # de baleiro. Dedúpase por id e o 500 tardío trátase como fin de datos.
    features: list[dict] = []
    vistos: set[str] = set()
    startindex = 0
    with httpx.Client(timeout=300.0, headers={"User-Agent": UA}) as c:
        while True:
            try:
                r = c.get("https://maps.effis.emergency.copernicus.eu/effis", params={
                    "service": "WFS", "version": "2.0.0", "request": "GetFeature",
                    "typenames": "modis.ba.poly",
                    "count": "500", "startindex": str(startindex),
                    "bbox": BBOX_LATLON,
                    "outputFormat": "geojson",
                })
                r.raise_for_status()
            except httpx.HTTPStatusError:
                if features:
                    break     # fin de datos á maneira deste servidor
                raise
            doc = json.loads(r.content)
            lote = doc.get("features", [])
            if not lote:
                break
            (destino / f"paxina-{startindex:05d}.json").write_bytes(r.content)
            novos = 0
            for f in lote:
                fid = str(f.get("id") or f.get("properties", {}).get("id") or "")
                if fid and fid in vistos:
                    continue
                vistos.add(fid)
                features.append(f)
                novos += 1
            startindex += len(lote)
            if novos == 0 or startindex > 20_000:
                break
            time.sleep(PAUSA_S)

    arbore, ines, _ = _concellos(raiz)

    saida: list[dict] = []
    resumo: dict[str, dict] = {}
    anos: set[int] = set()
    for f in features:
        g = f.get("geometry")
        p = f.get("properties") or {}
        if not g:
            continue
        try:
            xeom = shape(g)
            if not xeom.is_valid:
                xeom = xeom.buffer(0)
        except Exception:
            continue
        data = (p.get("FIREDATE") or "")[:10]
        try:
            ano = int(data[:4])
        except ValueError:
            continue
        anos.add(ano)
        ha = round(float(p.get("AREA_HA") or 0), 1)

        # EFFIS cobre Europa enteira, así que aquí chegan lumes de Portugal,
        # de Asturias e de León. E os que si son galegos moitas veces cruzan
        # o límite: preguntar se o CENTROIDE está DENTRO dun concello perdía
        # 42 incendios de fronteira e deixaba 2.022 alleos no ficheiro que se
        # serve, debuxándose fóra de Galicia.
        #
        # Agora pregúntase por intersección e asígnase ao concello que máis
        # superficie queimada leva. O que non toca Galicia non se garda.
        idx = arbore.query(xeom, predicate="intersects")
        ine, maior = None, 0.0
        partes: list[tuple[str, float]] = []
        for i in idx:
            try:
                a = xeom.intersection(arbore.geometries[i]).area
            except Exception:
                continue
            if a <= 0:
                continue
            partes.append((ines[i], a))
            if a > maior:
                ine, maior = ines[i], a
        if ine is None:
            continue          # fóra de Galicia: non é noso
        # A área asígnase enteira ao concello que máis leva, porque un
        # incendio é un feito e non se pode contar medio. As HECTÁREAS non:
        # repártense pola superficie que de verdade ardeu en cada un.
        #
        # Antes ían enteiras ao concello principal, e nun lume de fronteira
        # iso é un erro grande: o de Cualedro de 2022 ardeu tamén en
        # Portugal e en Monterrei, e Cualedro levaba as 40.227 hectáreas
        # enteiras. Sumando por concello daba máis superficie queimada da que
        # ardeu de verdade.
        dentro = sum(a for _, a in partes)
        resumo.setdefault(ine, {"n": 0, "ha": 0.0})["n"] += 1
        for k, a in partes:
            rc = resumo.setdefault(k, {"n": 0, "ha": 0.0})
            rc["ha"] = round(rc["ha"] + ha * (a / dentro if dentro else 1), 1)

        simple = xeom.simplify(TOL, preserve_topology=True)
        saida.append({
            "type": "Feature",
            "properties": {"a": ano, "d": data, "ha": ha, "ine": ine},
            "geometry": mapping(simple if not simple.is_empty else xeom),
        })

    web = raiz / "apps" / "web" / "public" / "datos"
    ruta = web / "lume-effis.geojson"
    ruta.write_text(
        json.dumps({"type": "FeatureCollection", "features": saida}, ensure_ascii=False),
        encoding="utf-8",
    )
    (web / "lume-effis-resumo.json").write_text(
        json.dumps({
            "actualizado": instante.date().isoformat(),
            "fonte": "EFFIS · Copernicus Emergency Management Service",
            "atribucion": f"Copernicus Service information {instante.year}",
            "clase_evidencia": "deteccion_satelital",
            "nota": "Áreas queimadas cartografadas desde satélite (MODIS, 250 m). "
                    "NON son perímetros oficiais: a resolución é grosa e os lumes "
                    "pequenos non aparecen. Complementa a SIRFOG, non o substitúe.",
            "anos": sorted(anos),
            "total": {"n": len(saida),
                      "ha": round(sum(f["properties"]["ha"] for f in saida), 1)},
            "por_concello": dict(sorted(resumo.items())),
        }, ensure_ascii=False),
        encoding="utf-8",
    )

    manifesto = {
        "fonte": FONTE_ID,
        "ingerido_o": instante.isoformat(timespec="seconds"),
        "areas": len(saida),
        "anos": sorted(anos),
        "ha_totais": round(sum(f["properties"]["ha"] for f in saida), 1),
        "silver_kb": ruta.stat().st_size // 1024,
        "sha256_primeira_paxina": hashlib.sha256(
            (destino / "paxina-00000.json").read_bytes()
        ).hexdigest(),
    }
    (destino / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return manifesto
