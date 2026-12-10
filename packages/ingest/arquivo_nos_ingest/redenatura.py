"""
Rede Natura 2000 en Galicia — que territorio está protexido por Europa.

Contesta unha pregunta que a ficha dun lugar non podía contestar: **este
sitio está protexido?** É unha das poucas capas onde a resposta é
xurídica, non estatística: unha ZEC ou unha ZEPA teñen consecuencias legais
sobre o que se pode facer nese monte.

**Por que o KMZ e non o shapefile.** MITECO publica os dous. O SHP son 132 MB
en coordenadas proxectadas e nesta máquina non hai `pyproj` para
reproxectar; o KMZ son 19 MB e o KML vai sempre en lon/lat WGS84, que é o
que o mapa necesita. Menos rede e menos dependencias para o mesmo dato.

**A URL que a propia web de MITECO publica está rota.** A aplicación de
descargas (`gis.miteco.gob.es/descargas/app/DescargaFichero`) devolve 400 en
todos os ficheiros. A que funciona é a ruta directa a
`/content/dam/`, e por iso vai escrita aquí en vez de construírse.

O ficheiro nacional trae 1.865 espazos; quédanse os que tocan Galicia,
comprobado contra a xeometría real dos 313 concellos e non polo nome.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import io
import json
import re
import zipfile
from pathlib import Path

import httpx
from shapely.geometry import Polygon, mapping, shape
from shapely.ops import unary_union
from shapely.prepared import prep

from .fontes import RexistroFontes, fonte_utilizable

FONTE_ID = "miteco-rn2000"
UA = ("ArquivoNos/0.1 (proxecto de memoria territorial de Galicia; "
      "contacto: https://arquivonos.com)")
URL = ("https://www.miteco.gob.es/content/dam/miteco/es/biodiversidad/"
       "servicios/banco-datos-naturaleza/3-rn2000/RN2000_Dic2025.kmz")

# O KML mete os atributos nunha táboa HTML dentro do <description>. Non é
# elegante, pero é o que hai: extráense por etiqueta, non por posición.
#
# NON existe un campo "Tipo": a figura de protección vén como dous
# indicadores separados, "ZEC: SI" e "ZEPA: SI", e un mesmo espazo pode ser
# as dúas cousas. Compóñense aquí para que a ficha poida dicilo nunha liña.
def _figura(attrs: dict) -> tuple[str | None, str | None]:
    """Devolve (figura declarada, figura inferida).

    O KMZ só afirma unha cousa: `ZEC: SI`. Non trae campo de ZEPA. Os 18
    espazos galegos sen esa marca teñen todos código `ES0000…`, que na
    codificación oficial da Rede Natura corresponde a ZEPA — pero iso é unha
    INFERENCIA nosa a partir do código, non algo que o ficheiro diga. §3.2
    obriga a distinguilas, así que van en campos separados e a interface
    amosa a inferida con outra palabra.
    """
    if (attrs.get("ZEC") or "").upper().startswith("S"):
        return "ZEC", None
    codigo = attrs.get("Código") or ""
    if codigo.startswith("ES0000"):
        return None, "ZEPA"
    return None, None


def _atributos(descricion: str) -> dict:
    """Le a táboa HTML do <description> do KML."""
    filas = re.findall(r"<td>([^<]*?):</td>\s*<td>([^<]*)</td>", descricion)
    return {k.strip(): v.strip() for k, v in filas}


def _poligonos(bloque: str):
    """Todos os aneis exteriores dun Placemark, cos seus buratos ignorados.

    Un espazo protexido pode ser un MultiGeometry con ducias de anacos
    (illas, enclaves). Ignóranse os `innerBoundaryIs`: para dicir "isto está
    protexido" abonda o contorno, e gardar buratos multiplicaría o peso.
    """
    saida = []
    for anel in re.findall(
        r"<outerBoundaryIs>.*?<coordinates>(.*?)</coordinates>", bloque, re.S
    ):
        puntos = []
        for trío in anel.split():
            partes = trío.split(",")
            if len(partes) >= 2:
                puntos.append((round(float(partes[0]), 5), round(float(partes[1]), 5)))
        if len(puntos) >= 4:
            try:
                p = Polygon(puntos)
                if not p.is_valid:
                    p = p.buffer(0)
                if not p.is_empty:
                    saida.append(p)
            except (ValueError, TypeError):
                continue
    return saida


def ingerir_rede_natura(raiz: Path, rexistro: RexistroFontes | None = None) -> dict:
    rexistro = rexistro or RexistroFontes.cargar()
    fonte_utilizable(rexistro[FONTE_ID])

    instante = dt.datetime.now(dt.timezone.utc)
    destino = raiz / "data" / "bronze" / FONTE_ID / instante.strftime("%Y-%m-%dT%H%M%SZ")
    destino.mkdir(parents=True, exist_ok=True)
    web = raiz / "apps" / "web" / "public" / "datos"

    with httpx.Client(timeout=600.0, follow_redirects=True,
                      headers={"User-Agent": UA}) as c:
        r = c.get(URL)
        r.raise_for_status()
    (destino / "RN2000.kmz").write_bytes(r.content)
    sha = hashlib.sha256(r.content).hexdigest()
    kml = zipfile.ZipFile(io.BytesIO(r.content)).read("doc.kml").decode("utf-8", "replace")

    # Galicia, para decidir que espazos entran. Compróbase contra a xeometría
    # real: hai espazos que se chaman igual noutras comunidades.
    concellos = json.loads((web / "concellos.geojson").read_text(encoding="utf-8"))
    galicia = prep(unary_union([shape(f["geometry"]) for f in concellos["features"]]))

    feicions, nacionais = [], 0
    for bloque in re.findall(r"<Placemark[^>]*>.*?</Placemark>", kml, re.S):
        nacionais += 1
        polis = _poligonos(bloque)
        if not polis:
            continue
        # `buffer(0)` pode devolver un MultiPolygon ao reparar un anel, así
        # que a lista non é sempre de polígonos simples: únese, non se
        # empaqueta.
        xeo = polis[0] if len(polis) == 1 else unary_union(polis)
        if not galicia.intersects(xeo):
            continue
        descr = re.search(r"<description>(.*?)</description>", bloque, re.S)
        attrs = _atributos(descr.group(1)) if descr else {}
        nome = attrs.get("Nombre") or (
            re.search(r"<name>(.*?)</name>", bloque, re.S).group(1).strip()
            if re.search(r"<name>", bloque) else None
        )
        if not nome:
            continue
        declarada, inferida = _figura(attrs)
        # Simplificar é seguro aquí: un espazo protexido non comparte
        # fronteira con outro, así que non se poden abrir fendas (ADR-0036).
        simple = xeo.simplify(0.0004, preserve_topology=True)
        if simple.is_empty or not simple.is_valid:
            simple = xeo
        feicions.append({
            "type": "Feature",
            "properties": {
                "n": nome,
                "t": declarada,
                "t_inferido": inferida,
                "codigo": attrs.get("Código") or None,
                "ha": attrs.get("Superficie (ha)") or None,
                "plan": (attrs.get("Nombre del Plan") or "").strip(" -") or None,
            },
            "geometry": mapping(simple),
        })

    feicions.sort(key=lambda f: f["properties"]["n"])
    # A xeometría completa queda en bronze e NON se serve: son 725 kB que
    # cargarían no arranque de TERRA e romperían o teito de §24 (ADR-0036).
    # O que a ficha necesita non é o polígono senón a resposta: que espazos
    # protexidos toca este concello. Iso pesa 30 veces menos.
    (destino / "galicia.geojson").write_text(
        json.dumps({"type": "FeatureCollection", "features": feicions},
                   ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )

    por_concello: dict[str, list] = {}
    for f in feicions:
        xeo = shape(f["geometry"])
        listo = prep(xeo)
        pr = f["properties"]
        for cf in concellos["features"]:
            ine = cf["properties"]["ine"]
            if listo.intersects(shape(cf["geometry"])):
                por_concello.setdefault(ine, []).append({
                    "n": pr["n"], "t": pr["t"], "ti": pr["t_inferido"],
                    "codigo": pr["codigo"], "ha": pr["ha"],
                })
    for v in por_concello.values():
        v.sort(key=lambda x: x["n"])

    (web / "redenatura-meta.json").write_text(json.dumps({
        "actualizado": instante.date().isoformat(),
        "fonte": "Rede Natura 2000 · Banco de Datos da Natureza, Ministerio "
                 "para la Transición Ecológica y el Reto Demográfico",
        "atribucion": "© Ministerio para la Transición Ecológica y el Reto Demográfico",
        "url_fonte": "https://www.miteco.gob.es/es/biodiversidad/servicios/"
                     "banco-datos-naturaleza/rn2000.html",
        "clase_evidencia": "dato_oficial",
        "nota": "Zonas de Especial Conservación (ZEC) e Zonas de Especial "
                "Protección para as Aves (ZEPA). Escala 1:50.000, actualizado "
                "a decembro de 2025. Os contornos están xeneralizados para o "
                "mapa: para calquera efecto legal vale o do BOE, non este.",
        "nota_figura": "O KMZ só afirma a condición de ZEC. Os espazos con "
                       "código ES0000… márcanse como ZEPA por inferencia a "
                       "partir da codificación oficial, non porque o ficheiro "
                       "o diga: por iso se amosan como «probable ZEPA».",
        "nota_xeometria": "Os polígonos non se serven ao navegador (725 kB "
                          "cargarían no arranque). Gárdanse en bronze e aquí "
                          "publícase o cruce por concello, que é a pregunta "
                          "que a ficha fai.",
        "espazos": len(feicions),
        "espazos_en_espana": nacionais,
        "concellos_con_espazo": len(por_concello),
        "por_concello": por_concello,
    }, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    manifesto = {
        "fonte": FONTE_ID,
        "ingerido_o": instante.isoformat(timespec="seconds"),
        "bytes_kmz": len(r.content),
        "sha256": sha,
        "placemarks_nacionais": nacionais,
        "espazos_en_galicia": len(feicions),
        "concellos_con_espazo": len(por_concello),
        "nota_metodo": "Filtro por intersección coa unión dos 313 concellos, "
                       "non polo nome. Ignóranse os buratos interiores dos "
                       "polígonos: abonda o contorno para dicir que está "
                       "protexido.",
    }
    (destino / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return manifesto
