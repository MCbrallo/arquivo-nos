"""
Verificador do estado das fontes (criterio de aceptación 20).

Non documenta o estado das fontes: compróbao contra a rede e escribe o
resultado. Se unha fonte cae, aquí vese.
"""

from __future__ import annotations

import concurrent.futures as cf
import datetime as dt
import json
from dataclasses import asdict, dataclass
from pathlib import Path

import httpx

from .fontes import Estado, Fonte, RexistroFontes

UA = "ArquivoNos/0.1 (proxecto de memoria territorial de Galicia; contacto: https://arquivonos.com)"
TIMEOUT = 30.0

# Sonda concreta por fonte. Cando unha fonte necesita parámetros para responder
# de verdade, van aquí: comprobar só a portada non demostra nada.
SONDAS: dict[str, str] = {
    "ideg-limites-administrativos": (
        "https://ideg.xunta.gal/servizos/rest/services/LimitesAdministrativos"
        "/LimitesAdministrativos/MapServer/12/query"
        "?where=1%3D1&returnCountOnly=true&f=json"
    ),
    "ige-api-datos": (
        "https://www.ige.gal/igebdt/igeapi/json/metadatos/1552"
    ),
    "ign-pnoa-historico": (
        "https://www.ign.es/wms/pnoa-historico"
        "?service=WMS&request=GetCapabilities&version=1.3.0"
    ),
    "ign-pnoa-ma": (
        "https://www.ign.es/wms-inspire/pnoa-ma"
        "?service=WMS&request=GetCapabilities&version=1.3.0"
    ),
    "ign-base-wms": (
        "https://www.ign.es/wms-inspire/ign-base"
        "?service=WMS&request=GetCapabilities&version=1.3.0"
    ),
    "ign-mdt-wcs": (
        "https://servicios.idee.es/wcs-inspire/mdt"
        "?service=WCS&request=GetCapabilities"
    ),
    "ign-unidades-administrativas-wfs": (
        "https://www.ign.es/wfs-inspire/unidades-administrativas"
        "?service=WFS&request=GetCapabilities"
    ),
    "catastro-inspire-wfs": (
        "https://ovc.catastro.meh.es/INSPIRE/wfsCP.aspx"
        "?service=wfs&request=getcapabilities"
    ),
    "ine-api": "https://servicios.ine.es/wstempus/js/ES/DATOS_TABLA/2879?nult=1",
    "boe-api": "https://www.boe.es/datosabiertos/api/boe/sumario/20260727",
    "datos-gob-es": "https://datos.gob.es/apidata/catalog/dataset?_pageSize=1",
    "copernicus-stac": "https://catalogue.dataspace.copernicus.eu/stac/collections",
    "effis-wms": (
        "https://maps.effis.emergency.copernicus.eu/effis"
        "?service=WMS&request=GetCapabilities"
    ),
    "gbif": "https://api.gbif.org/v1/occurrence/search?country=ES&limit=1",
    "openalex": "https://api.openalex.org/works?per-page=1",
    "wikidata": (
        "https://query.wikidata.org/sparql?format=json"
        "&query=SELECT%20%3Fs%20WHERE%20%7B%3Fs%20wdt%3AP31%20wd%3AQ2074737%7D%20LIMIT%201"
    ),
    "overpass-osm": "https://overpass-api.de/api/status",
    "abertos-xunta": "https://abertos.xunta.gal/",
    "dog": "https://www.xunta.gal/diario-oficial-galicia/portalPublicoHome.do",
    "galiciana": "https://biblioteca.galiciana.gal/",
    "galicia-nomeada": "https://galicianomeada.xunta.gal/",
    "cnig-descargas": "https://centrodedescargas.cnig.es/CentroDescargas/",
}

# Cabeceiras esixidas por servizos concretos, descubertas na auditoría.
CABECEIRAS: dict[str, dict[str, str]] = {
    # Sen isto o BOE devolve 400. Comprobado o 2026-07-28.
    "boe-api": {"Accept": "application/xml"},
}


@dataclass
class Resultado:
    fonte_id: str
    nome: str
    estado_declarado: str
    sondada: bool
    ok: bool | None
    codigo: int | None = None
    bytes: int | None = None
    ms: int | None = None
    detalle: str = ""

    @property
    def simbolo(self) -> str:
        if not self.sondada:
            return "—"
        return "OK" if self.ok else "FALLO"


def _sondar(fonte: Fonte, cliente: httpx.Client) -> Resultado:
    base = Resultado(
        fonte_id=fonte.id,
        nome=fonte.nome,
        estado_declarado=fonte.estado.value,
        sondada=False,
        ok=None,
    )

    if fonte.estado is Estado.BLOQUEADA:
        base.detalle = (fonte.bloqueo or {}).get("motivo", "bloqueada")
        return base

    url = SONDAS.get(fonte.id) or fonte.endpoint
    if not url:
        base.detalle = "sen sonda definida"
        return base

    base.sondada = True
    inicio = dt.datetime.now(dt.timezone.utc)
    try:
        r = cliente.get(url, headers=CABECEIRAS.get(fonte.id, {}))
        base.codigo = r.status_code
        base.bytes = len(r.content)
        base.ok = r.status_code == 200 and len(r.content) > 0
        if not base.ok:
            base.detalle = f"HTTP {r.status_code}"
    except Exception as e:  # noqa: BLE001 — queremos rexistrar calquera fallo de rede
        base.ok = False
        base.detalle = f"{type(e).__name__}: {e}"[:160]
    finally:
        base.ms = int(
            (dt.datetime.now(dt.timezone.utc) - inicio).total_seconds() * 1000
        )
    return base


def verificar_todas(
    rexistro: RexistroFontes | None = None, paralelismo: int = 8
) -> list[Resultado]:
    rexistro = rexistro or RexistroFontes.cargar()
    with httpx.Client(
        timeout=TIMEOUT, follow_redirects=True, headers={"User-Agent": UA}
    ) as cliente:
        with cf.ThreadPoolExecutor(max_workers=paralelismo) as pool:
            return list(pool.map(lambda f: _sondar(f, cliente), rexistro))


def gardar_informe(resultados: list[Resultado], destino: Path) -> Path:
    destino.parent.mkdir(parents=True, exist_ok=True)
    doc = {
        "xerado": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
        "total": len(resultados),
        "ok": sum(1 for r in resultados if r.ok),
        "fallos": sum(1 for r in resultados if r.ok is False),
        "non_sondadas": sum(1 for r in resultados if not r.sondada),
        "resultados": [asdict(r) for r in resultados],
    }
    destino.write_text(
        json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return destino
