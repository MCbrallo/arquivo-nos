"""
Tres capas do IDEG que faltaban: aeroxeradores, viñedo e sendas.

**Os aeroxeradores** son o mapa máis político que se pode debuxar hoxe en
Galicia, e a plataforma debúxao sen opinar: 4.820 xirando e 301 en
tramitación, cada un co seu parque, o diámetro da pa e a altura da torre.
Quen vive nunha parroquia ve o que ten enriba e o que lle vén.

Ollo coa cifra: as capas teñen 5.163 e 386 rexistros, pero inclúen torres de
medición e subestacións. Fíltrase por `INFRAEST='AEROXERADOR'`, que é o que
se debuxa, e por iso o reconto propio non coincide co da capa.

**O viñedo** remata a gastronomía por baixo. Sabiamos que Doade está en
Amandi porque o di o prego; agora sábese onde está plantada a viña. Son
348.149 parcelas, así que non se serven unha a unha: agréganse por concello
en hectáreas, que é o que se pode ler nun mapa.

**As sendas** veñen case montadas: 266 etapas con nome, pendente media,
ficha en PDF e ata sete fotografías cada unha.

Licenza: as tres son da Xunta, CC BY-SA 4.0, coa mesma atribución literal
que xa usan o patrimonio e os incendios.
"""

from __future__ import annotations

import datetime as dt
import json
import math
from collections import defaultdict
from pathlib import Path

import httpx

from .fontes import RexistroFontes, fonte_utilizable

FONTE_ID = "ideg-extra"
UA = ("ArquivoNos/0.1 (proxecto de memoria territorial de Galicia; "
      "contacto: https://arquivonos.com)")
BASE = "https://ideg.xunta.gal/servizos/rest/services"


def _etrs89_a_wgs84(x: float, y: float, fuso: int = 29) -> tuple[float, float]:
    """UTM ETRS89 a graos. O IDEG serve X e Y en metros e o mapa quere graos.

    Non se usa pyproj para non engadir unha dependencia por unha conversión:
    a fórmula inversa de Krüger dá centímetros de erro, que nun mapa de país
    non existen.
    """
    a, f = 6378137.0, 1 / 298.257222101
    e2 = f * (2 - f)
    e1 = (1 - math.sqrt(1 - e2)) / (1 + math.sqrt(1 - e2))
    x -= 500000.0
    m = y / 0.9996
    mu = m / (a * (1 - e2 / 4 - 3 * e2**2 / 64 - 5 * e2**3 / 256))
    p1 = (mu + (3 * e1 / 2 - 27 * e1**3 / 32) * math.sin(2 * mu)
          + (21 * e1**2 / 16 - 55 * e1**4 / 32) * math.sin(4 * mu)
          + (151 * e1**3 / 96) * math.sin(6 * mu))
    c1 = e2 / (1 - e2) * math.cos(p1) ** 2
    t1 = math.tan(p1) ** 2
    n1 = a / math.sqrt(1 - e2 * math.sin(p1) ** 2)
    r1 = a * (1 - e2) / (1 - e2 * math.sin(p1) ** 2) ** 1.5
    d = x / (n1 * 0.9996)
    lat = p1 - (n1 * math.tan(p1) / r1) * (
        d**2 / 2 - (5 + 3 * t1 + 10 * c1 - 4 * c1**2 - 9 * e2 / (1 - e2)) * d**4 / 24
        + (61 + 90 * t1 + 298 * c1 + 45 * t1**2 - 252 * e2 / (1 - e2) - 3 * c1**2) * d**6 / 720)
    lon = (d - (1 + 2 * t1 + c1) * d**3 / 6
           + (5 - 2 * c1 + 28 * t1 - 3 * c1**2 + 8 * e2 / (1 - e2) + 24 * t1**2) * d**5 / 120
           ) / math.cos(p1)
    lon0 = math.radians(-6 * (30 - fuso) - 3)
    return math.degrees(lon) + math.degrees(lon0), math.degrees(lat)


def _a_duas_dimensions(c):
    """Deixa cada punto en [lon, lat] e nada máis.

    O IDEG devolve as sendas con catro valores por punto: lonxitude,
    latitude, unha altura que sempre é cero e unha medida que sempre é nula.
    Ese lastre era a metade dos sete megas do ficheiro, e non se ve.
    """
    if c and isinstance(c[0], (int, float)):
        return [round(float(c[0]), 5), round(float(c[1]), 5)]
    return [_a_duas_dimensions(x) for x in c]


def _consultar(c: httpx.Client, ruta: str, capa: int, campos: str,
               xeometria: bool = True, paso: int = 1000) -> list[dict]:
    """Todo o contido dunha capa, paxinando. ArcGIS corta aos 1.000 e non avisa."""
    saida, desde = [], 0
    while True:
        r = c.get(f"{BASE}/{ruta}/MapServer/{capa}/query", params={
            "where": "1=1", "outFields": campos, "f": "geojson" if xeometria else "json",
            "outSR": 4326, "resultOffset": desde, "resultRecordCount": paso,
            "returnGeometry": str(xeometria).lower(),
        })
        if r.status_code != 200:
            break
        d = r.json()
        lote = d.get("features", [])
        if not lote:
            break
        saida.extend(lote)
        if len(lote) < paso:
            break
        # Avánzase polo que devolveu, non polo que se pediu: se a capa ten un
        # maxRecordCount menor ca `paso`, o servidor recorta en silencio e
        # sumar `paso` saltaría a diferenza. Así perdéronse 174.000 parcelas.
        desde += len(lote)
        if desde > 400000:
            break
    return saida


def _limites(raiz: Path):
    """Os 313 concellos, listos para preguntar en que concello cae un punto."""
    from shapely.geometry import shape
    from shapely.strtree import STRtree

    bronce = raiz / "data" / "bronze" / "ideg-limites-administrativos"
    ficheiro = sorted(bronce.glob("*/concellos.geojson"))[-1]
    gj = json.loads(ficheiro.read_text(encoding="utf-8"))
    xeos = [shape(f["geometry"]) for f in gj["features"]]
    ines = [str(f["properties"]["CODCONC"]) for f in gj["features"]]
    return xeos, ines, STRtree(xeos)


def _cruzar_codigos(c: httpx.Client, raiz: Path, mostra: int = 30,
                    limiar: float = 0.85) -> tuple[dict[str, str], int]:
    """Código do rexistro vitícola → código INE, comprobado contra os límites.

    Devolve o dicionario e cantos códigos quedaron fóra por non decidirse.
    Un código que non gañe por `limiar` non entra: prefírese perder unhas
    parcelas antes que poñelas nun concello que non lles toca.
    """
    from shapely.geometry import shape

    xeos, ines, arbore = _limites(raiz)
    ruta = f"{BASE}/Viticola/Viticola/MapServer/0/query"

    # Que códigos existen. Pídese o resumo, non as 348.149 filas.
    r = c.get(ruta, params={
        "where": "1=1", "outFields": "PROVINCIA,MUNICIPIO",
        "returnDistinctValues": "true", "returnGeometry": "false", "f": "json",
    })
    pares = sorted({(f["attributes"]["PROVINCIA"], f["attributes"]["MUNICIPIO"])
                    for f in r.json().get("features", [])
                    if f["attributes"].get("PROVINCIA") is not None
                    and f["attributes"].get("MUNICIPIO") is not None})

    cruce: dict[str, str] = {}
    dubidosos = 0
    for i, (pv, mu) in enumerate(pares):
        declarado = f"{int(pv):02d}{int(mu):03d}"
        r = c.get(ruta, params={
            "where": f"PROVINCIA={int(pv)} AND MUNICIPIO={int(mu)}",
            "outFields": "OBJECTID", "f": "geojson", "outSR": 4326,
            "resultRecordCount": mostra, "returnGeometry": "true",
        })
        votos: dict[str, int] = defaultdict(int)
        for f in r.json().get("features", []):
            if not f.get("geometry"):
                continue
            p = shape(f["geometry"]).representative_point()
            for idx in arbore.query(p):
                if xeos[idx].contains(p):
                    votos[ines[idx]] += 1
                    break
        total = sum(votos.values())
        if not total:
            dubidosos += 1
            continue
        gaña, contos = max(votos.items(), key=lambda x: x[1])
        if contos / total >= limiar:
            cruce[declarado] = gaña
        else:
            dubidosos += 1
            print(f"    código {declarado} sen maioría clara "
                  f"({contos}/{total}), descártase", flush=True)
        if (i + 1) % 40 == 0:
            print(f"    equivalencias: {i + 1}/{len(pares)}", flush=True)
    return cruce, dubidosos


def ingerir_ideg_extra(raiz: Path, rexistro: RexistroFontes | None = None) -> dict:
    rexistro = rexistro or RexistroFontes.cargar()
    fonte_utilizable(rexistro[FONTE_ID])

    instante = dt.datetime.now(dt.timezone.utc)
    destino = raiz / "data" / "bronze" / FONTE_ID / instante.strftime("%Y-%m-%dT%H%M%SZ")
    destino.mkdir(parents=True, exist_ok=True)
    web = raiz / "apps" / "web" / "public" / "datos"
    manifesto: dict = {"fonte": FONTE_ID, "ingerido_o": instante.isoformat(timespec="seconds")}

    with httpx.Client(timeout=180.0, follow_redirects=True,
                      headers={"User-Agent": UA}) as c:
        # ── 1. Aeroxeradores ────────────────────────────────────────────
        muiños = []
        for capa, estado in ((4, "xira"), (1, "en tramitación")):
            for f in _consultar(c, "RecursosEnerxeticos/enerxia_eolica_v2", capa,
                                "NOME,DIAM,ALT,INFRAEST,ETRS89_X,ETRS89_Y",
                                xeometria=False):
                a = f["attributes"]
                if (a.get("INFRAEST") or "").upper() != "AEROXERADOR":
                    continue
                if not (a.get("ETRS89_X") and a.get("ETRS89_Y")):
                    continue
                lon, lat = _etrs89_a_wgs84(a["ETRS89_X"], a["ETRS89_Y"])
                muiños.append([round(lon, 5), round(lat, 5),
                               (a.get("NOME") or "")[:64], estado,
                               round(a.get("ALT") or 0), round(a.get("DIAM") or 0)])
        (web / "eolico.json").write_text(json.dumps({
            "actualizado": instante.date().isoformat(),
            "fonte": "Rexistro de instalacións eólicas de Galicia",
            "atribucion": "Fonte dos datos: Xunta de Galicia (CC BY-SA 4.0)",
            "url_fonte": "https://ideg.xunta.gal/",
            "clase_evidencia": "rexistro_oficial",
            "nota": "Aeroxerador a aeroxerador, co seu parque, a altura de "
                    "torre e o diámetro de pa. Os que xiran e os que están en "
                    "tramitación amósanse distinto: non é o mesmo.",
            "aeroxeradores": muiños,
        }, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        manifesto["aeroxeradores"] = len(muiños)

        # ── 2. Sendas ───────────────────────────────────────────────────
        sendas = []
        for f in _consultar(c, "sendas/sendas", 0,
                            "NAME,AVG_SLOPE,LONXITUDE,FICHA"):
            g = f.get("geometry") or {}
            p = f.get("properties", {})
            if not g.get("coordinates"):
                continue
            # A ficha e as fotos veñen como nome de ficheiro solto, sen a ruta
            # do servidor. Gárdase o nome tal cal: inventar un URL que non se
            # comprobou sería peor que non ter ligazón.
            sendas.append({"n": (p.get("NAME") or "")[:70],
                           "pendente": round(float(p.get("AVG_SLOPE") or 0), 1),
                           "km": round(float(p.get("LONXITUDE") or 0), 2),
                           "ficha": p.get("FICHA") or "",
                           "xeo": {"type": g["type"],
                                   "coordinates": _a_duas_dimensions(g["coordinates"])}})
        (web / "sendas.json").write_text(json.dumps({
            "actualizado": instante.date().isoformat(),
            "fonte": "Sendas de Galicia",
            "atribucion": "Fonte dos datos: Xunta de Galicia (CC BY-SA 4.0)",
            "url_fonte": "https://ideg.xunta.gal/",
            "clase_evidencia": "rexistro_oficial",
            "sendas": sendas,
        }, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        manifesto["sendas"] = len(sendas)

        # ── 3. Viñedo, agregado por concello ────────────────────────────
        # 348.149 parcelas non se serven ao navegador. O que se pode ler
        # nun mapa é canta viña ten cada concello.
        #
        # Pero antes hai que resolver o código. O rexistro vitícola trae
        # PROVINCIA e MUNICIPIO, e parecen INE, e non o son: nunha mostra de
        # 480 parcelas comprobadas contra os límites reais, 160 caían noutro
        # concello. Declaraba Parada de Sil onde a parcela está en Padrenda.
        # Un código que case acerta é peor que ningún, porque ninguén o mira.
        #
        # Non se corrixe a ollo nin se supón un desprazamento: constrúese a
        # equivalencia medindo. Para cada código declarado báixanse parcelas
        # con xeometría, mírase en que concello caen de verdade e queda o que
        # gaña. O código que non gañe con claridade non se usa.
        cruce, dubidosos = _cruzar_codigos(c, raiz)
        manifesto["vinedo_codigos"] = len(cruce)
        manifesto["vinedo_codigos_dubidosos"] = dubidosos

        hectareas: dict[str, float] = defaultdict(float)
        parcelas: dict[str, int] = defaultdict(int)
        perdidas = 0
        desde = 0
        while desde < 400000:
            r = c.get(f"{BASE}/Viticola/Viticola/MapServer/0/query", params={
                "where": "1=1",
                "outFields": "PROVINCIA,MUNICIPIO,SUP_SIGPAC_DEC",
                "f": "json", "returnGeometry": "false",
                "orderByFields": "OBJECTID",
                "resultOffset": desde, "resultRecordCount": 1000,
            })
            if r.status_code != 200:
                break
            lote = r.json().get("features", [])
            if not lote:
                break
            for f in lote:
                a = f["attributes"]
                pv, mu = a.get("PROVINCIA"), a.get("MUNICIPIO")
                if pv is None or mu is None:
                    perdidas += 1
                    continue
                ine = cruce.get(f"{int(pv):02d}{int(mu):03d}")
                if ine is None:
                    perdidas += 1
                    continue
                parcelas[ine] += 1
                sup = a.get("SUP_SIGPAC_DEC")
                if sup:
                    hectareas[ine] += float(sup)
            desde += len(lote)
            if desde % 50000 < 1000:
                print(f"    viñedo: {desde:,} parcelas", flush=True)
        (web / "vinedo.json").write_text(json.dumps({
            "actualizado": instante.date().isoformat(),
            "fonte": "Rexistro Vitícola de Galicia",
            "atribucion": "Fonte dos datos: Xunta de Galicia (CC BY-SA 4.0)",
            "url_fonte": "https://ideg.xunta.gal/",
            "clase_evidencia": "rexistro_oficial",
            "nota": "Parcelas de viñedo rexistrado, agregadas por concello. As "
                    "348.149 parcelas non se serven unha a unha: o que se le "
                    "nun mapa é canta viña ten cada lugar.",
            "nota_metodo": "O rexistro vitícola non usa códigos INE, aínda que "
                           "o parezan. Cada concello asignouse comprobando "
                           "contra os límites reais onde caen as súas parcelas, "
                           "non fiándose do código.",
            "por_concello": {k: {"parcelas": v, "ha": round(hectareas.get(k, 0), 1)}
                             for k, v in sorted(parcelas.items())},
        }, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        manifesto["vinedo_concellos"] = len(parcelas)
        manifesto["vinedo_parcelas"] = sum(parcelas.values())
        manifesto["vinedo_parcelas_sen_concello"] = perdidas

    (destino / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifesto
