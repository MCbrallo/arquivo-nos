"""
Festas de Interese Turístico e museos de Galicia — dos KML oficiais.

Dúas descargas directas do portal Abertos (CC BY-SA 4.0, xa verificada):
· Festas de Interese Turístico: georreferenciadas, con rango de declaración.
· Sistema Galego de Museos: 87 museos con coordenadas e contacto.

Os KML da Xunta veñen en iso-8859-1 aínda que digan XML: decodificar
explicitamente ou os acentos morren.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
from pathlib import Path

import httpx

from .fontes import RexistroFontes, fonte_utilizable

UA = "ArquivoNos/0.1 (proxecto de memoria territorial de Galicia; contacto: https://arquivonos.com)"

URL_FESTAS = ("https://abertos.xunta.gal/catalogo/cultura-ocio-deporte/-/dataset"
              "/0019/festas-interese-turistico/001/descarga-directa-ficheiro.kml")
URL_MUSEOS = "https://ficheiros-web.xunta.gal/abertos/museos/LocalizacionsMuseosGalicia.kml"


def _texto_plano(html: str) -> str:
    s = re.sub(r"<[^>]+>", " ", html or "")
    return re.sub(r"\s+", " ", s).strip()


def _parsear_kml(contido: bytes) -> list[dict]:
    """
    Parseo TOLERANTE por expresións regulares: os KML da Xunta traen HTML
    sen escapar dentro de <description> (o das festas rompe ElementTree na
    liña 16 cun & solto). Para extraer nome+coordenadas+descrición non fai
    falta un árbore XML válido.
    """
    texto = contido.decode("iso-8859-1")
    out = []
    for bloque in re.findall(r"<Placemark[^>]*>(.*?)</Placemark>", texto, re.S):
        m_nome = re.search(r"<name>(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?</name>", bloque, re.S)
        m_coor = re.search(r"<coordinates>\s*([-\d.]+),([-\d.]+)", bloque)
        m_desc = re.search(r"<description>(?:<!\[CDATA\[)?(.*?)(?:\]\]>)?</description>", bloque, re.S)
        if not m_nome or not m_coor:
            continue
        nome = _texto_plano(m_nome.group(1))
        if not nome:
            continue
        try:
            lon, lat = float(m_coor.group(1)), float(m_coor.group(2))
        except ValueError:
            continue
        desc = _texto_plano(m_desc.group(1)) if m_desc else ""
        out.append({"nome": nome, "desc": desc[:400], "lon": lon, "lat": lat})
    return out


def ingerir_festas_museos(raiz: Path, rexistro: RexistroFontes | None = None) -> dict:
    rexistro = rexistro or RexistroFontes.cargar()
    fonte = rexistro["abertos-xunta"]
    fonte_utilizable(fonte)

    instante = dt.datetime.now(dt.timezone.utc)
    destino = raiz / "data" / "bronze" / "xunta-festas-museos" / instante.strftime("%Y-%m-%dT%H%M%SZ")
    destino.mkdir(parents=True, exist_ok=True)
    web = raiz / "apps" / "web" / "public" / "datos"

    resultados = {}
    with httpx.Client(timeout=120.0, follow_redirects=True,
                      headers={"User-Agent": UA}) as c:
        for clave, url in (("festas", URL_FESTAS), ("museos", URL_MUSEOS)):
            r = c.get(url)
            r.raise_for_status()
            (destino / f"{clave}.kml").write_bytes(r.content)
            pezas = _parsear_kml(r.content)
            feats = [{
                "type": "Feature",
                "properties": {"n": p["nome"], "d": p["desc"] or None},
                "geometry": {"type": "Point",
                             "coordinates": [round(p["lon"], 5), round(p["lat"], 5)]},
            } for p in pezas]
            # Un ficheiro baleiro non se serve. O KML das festas está roto en
            # orixe (a "descarga directa" devolve HTML), e deixar un
            # FeatureCollection sen nada era finxir unha capa que non existe
            # (§30). Se algún día o arranxan, este mesmo código escríbeo.
            ruta = web / f"{clave}.geojson"
            if feats:
                ruta.write_text(
                    json.dumps({"type": "FeatureCollection", "features": feats},
                               ensure_ascii=False, separators=(",", ":")),
                    encoding="utf-8",
                )
            elif ruta.exists():
                ruta.unlink()
            resultados[clave] = {
                "n": len(feats),
                "sha256": hashlib.sha256(r.content).hexdigest(),
            }

    manifesto = {
        # A fonte é a que se comprobou, e chámase como no rexistro. Poñer
        # aquí un identificador inventado («xunta-festas-museos») deixaba un
        # rastro de proveniencia que non se pode resolver contra
        # `data/fontes.yaml`, e a licenza que se aplica é a do portal de
        # datos abertos, non a dun rexistro que non existe.
        "fonte": "abertos-xunta",
        "ficheiros_do_catalogo": [
            "festas-de-interese-turistico-de-galicia",
            "localizacions-museos-galicia",
        ],
        "ingerido_o": instante.isoformat(timespec="seconds"),
        "licenza": "CC-BY-SA-4.0",
        "atribucion": "Fonte dos datos: Xunta de Galicia",
        **resultados,
    }
    (destino / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return manifesto
