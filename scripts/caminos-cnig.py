"""
Os camiños de Santiago, da fonte oficial: o IGN.

## Por que se cambia de fonte

A rede que había viña de OpenStreetMap, e OSM é o que é: unha colleita
voluntaria e desigual. Iso trouxo dous problemas que non se arranxan
limpando o resultado, porque están na orixe.

**Os ocos.** Un camiño en OSM é unha relación de vías, e nada garante que
as vías estean todas nin que se toquen. Medidos os extremos de cada
compoñente do francés, o portugués, o norte e a prata: a mediana de
separación é de CERO (son bifurcacións, non cortes), pero unha minoría
teñen ocos reais de ata cincuenta e un quilómetros. Iso é o que se ve na
pantalla como un camiño que empeza e remata sen chegar a ningures.

**O que falta.** A Vía Tolosana e a Lemovicensis, dúas das catro vías
históricas de Francia, non están cartografadas en OSM: da primeira só hai
un anaco de dous quilómetros. Non se poden debuxar as que faltan por moito
que se limpe o que hai.

## A fonte

O Centro Nacional de Información Xeográfica publica os camiños **etapa a
etapa**, en KML, revisados co Consejo Jacobeo: 76 camiños e 1.073 etapas,
coas catro vías francesas enteiras. Etapa a etapa quere dicir que a
xeometría vén xa partida por onde se dorme, non por onde alguén deixou de
cartografar: os ocos que quedan son os que hai no camiño de verdade.

Licenza compatible con CC BY 4.0 (Orde FOM/2807/2015): úsase citando o
IGN, que é o que fai a atribución da capa.

## Por que xa non hai nada de OSM

Durante un tempo conserváronse os Jakobswege de Centroeuropa, que só están
en OSM. Non se conservan. Non son camiños oficiais de ningún rexistro, e
na pantalla eran o contrario dun camiño: unha maraña de centos de tramos
que empezaban e remataban en calquera parte, porque cada asociación local
marca o seu tramo e ninguén cose o conxunto. Úsanse os oficiais e
nada máis: mellor dicir «isto é a rede oficial» e que sexa
certo, que debuxar todo o que hai e que ningunha liña se poida crer.

Aquí só entra o que publica o IGN. Todo o que se debuxa está revisado co
Consejo Jacobeo.

Escribe `apps/web/public/datos/caminos-europa.geojson`. Con `--de-bronze`
reconstrúeo desde as etapas xa baixadas, sen tocar a rede.
"""

from __future__ import annotations

import datetime as dt
import json
import math
import re
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

from rutas import Datos  # noqa: E402

WEB = Datos()
BRONZE = RAIZ / "data" / "bronze" / "cnig-caminos"
SAIDA = WEB / "caminos-europa.geojson"

CATALOGO = "https://centrodedescargas.cnig.es/CentroDescargas/loadCamSan.do"
DESCARGA = ("https://centrodedescargas.cnig.es/CentroDescargasRWS/rest/"
            "descargarArchivo/usuarioMovil/")
UA = "arquivo-nos (proxecto de memoria territorial; https://arquivonos.com)"

# Que código do CNIG é que camiño dos nosos. Os que non están aquí van a
# `espana`: son camiños oficiais recoñecidos que non pasan por Galicia.
#
# O CNIG parte algúns dos nosos en varios: o francés ten o troncal, o de
# Aragón e o de Navarra, e o portugués vén de Lisboa, de Porto e de Tui.
CLASE_DE_CODIGO: dict[str, str] = {
    "CSFFR": "frances", "CSFVA": "frances", "CSFVN": "frances",
    "CSNCN": "norte",
    "CSNCP": "primitivo",
    "CSGCI": "ingles",
    "CSGPT": "portugues", "CSPLT": "portugues", "CSPBL": "portugues",
    "CSPIS": "portugues", "CSPVP": "portugues",
    "CSGPC": "portugues_costa", "CSPPC": "portugues_costa",
    "CSGIN": "inverno",
    "CSGFM": "fisterra",
    "CSACM": "prata", "CSCZA": "prata",
    "CSEFT": "turonensis",
    "CSEFP": "podiensis",
    "CSEFL": "lemovicensis",
    "CSEFA": "tolosana",
}

# Os camiños de Francia que non son unha das catro vías históricas: son
# ramais e enlaces, e van co gris da rede, non cunha cor propia.
PREFIXO_FRANCIA = ("CSEC", "CSEF", "CSEG", "CSEM", "CSER", "CSEV")

MINIMO_KM = 20


def _km(pts) -> float:
    t = 0.0
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        dx = (x2 - x1) * 111.32 * math.cos(math.radians((y1 + y2) / 2))
        t += math.hypot(dx, (y2 - y1) * 110.57)
    return t


def _pedir(url: str, intentos: int = 3) -> bytes:
    ultimo: Exception | None = None
    for i in range(intentos):
        try:
            p = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(p, timeout=120) as r:
                return r.read()
        except Exception as e:  # noqa: BLE001
            ultimo = e
            time.sleep(3 * (i + 1))
    raise RuntimeError(f"{url}: {ultimo}")


def catalogo() -> list[dict]:
    """Os 76 camiños co seu código, nome e as etapas que os forman."""
    import html as H
    h = _pedir(CATALOGO).decode("utf-8", "replace")
    bloques = re.split(r'<div id="mostrarDatosCamino_([A-Z0-9]+)"', h)
    saida = []
    for i in range(1, len(bloques), 2):
        cod, corpo = bloques[i], bloques[i + 1]
        m = re.search(r'butnBlancoLin[^>]*>\s*(.*?)\s*</div>', corpo, re.S)
        nome = H.unescape(re.sub(r"\s+", " ", m.group(1))).strip() if m else cod
        filas = re.findall(
            r'data-th="Archivo"[^>]*>\s*(.*?)\s*</td>.*?'
            r'descargarArchivo/usuarioMovil/(\d+)', corpo, re.S)
        saida.append({"cod": cod, "nome": nome,
                      "etapas": [{"f": H.unescape(f).strip(), "id": x}
                                 for f, x in filas]})
    return saida


def liñas_do_kml(cru: bytes) -> list[list[list[float]]]:
    """As liñas dun KML de etapa. Só coordenadas: o resto do KML son
    estilos e a ficha da etapa, que aquí non se usan."""
    try:
        raiz = ET.fromstring(cru)
    except ET.ParseError:
        return []
    ns = {"k": "http://www.opengis.net/kml/2.2"}
    saida = []
    for c in raiz.iter():
        if not c.tag.endswith("}coordinates") and c.tag != "coordinates":
            continue
        pts = []
        for tripla in (c.text or "").split():
            partes = tripla.split(",")
            if len(partes) < 2:
                continue
            try:
                pts.append([round(float(partes[0]), 5), round(float(partes[1]), 5)])
            except ValueError:
                continue
        if len(pts) >= 2:
            saida.append(pts)
    del ns
    return saida


def _pegar(anacos: list[list[list[float]]], metros: float = 60.0
           ) -> list[list[list[float]]]:
    """Fai coincidir os extremos que case coinciden.

    Cada etapa do CNIG é un ficheiro á parte, dixitalizado por separado, e
    a fin dunha e o principio da seguinte non caen no mesmo punto exacto:
    quedan a uns metros. `linemerge` esixe igualdade exacta, así que sen
    isto cada etapa é a súa propia compoñente e o camiño vese partido en
    tantos anacos coma xornadas.

    Non se moven todos os puntos, só os EXTREMOS, e só ata o veciño máis
    próximo dentro do raio: a xeometría do camiño non se toca, únese o que
    xa estaba unido no terreo."""
    grao = metros / 111320.0
    # Reixa espacial: buscar o veciño percorrendo unha lista é cuadrático e
    # con corenta mil liñas non remata. Coa reixa só se miran as nove
    # celas de arredor.
    reixa: dict[tuple[int, int], list[float]] = {}

    def ancora(p: list[float]) -> list[float]:
        cx, cy = int(p[0] / grao), int(p[1] / grao)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                a = reixa.get((cx + dx, cy + dy))
                if a is not None and abs(a[0] - p[0]) < grao \
                        and abs(a[1] - p[1]) < grao:
                    return a
        reixa[(cx, cy)] = list(p)
        return reixa[(cx, cy)]

    saida = []
    for a in anacos:
        if len(a) < 2:
            continue
        novo = list(a)
        novo[0] = list(ancora(novo[0]))
        novo[-1] = list(ancora(novo[-1]))
        saida.append(novo)
    return saida


def simplificar(anacos: list[list[list[float]]]) -> list[list[list[float]]]:
    """Xunta e simplifica.

    O pegado é imprescindible aquí: cada etapa dixitalizouse aparte e as
    contiguas non comparten o punto exacto, e `linemerge` esixe igualdade
    exacta."""
    from shapely.geometry import LineString, MultiLineString
    from shapely.ops import linemerge
    anacos = _pegar(anacos)
    liñas = [LineString(a) for a in anacos if len(a) >= 2]
    if not liñas:
        return []
    xunto = linemerge(MultiLineString(liñas))
    partes = list(xunto.geoms) if hasattr(xunto, "geoms") else [xunto]
    cruas = []
    for liña in partes:
        if _km(liña.coords) < 0.3:
            continue
        fina = liña.simplify(0.0015, preserve_topology=False)
        cruas.append([[round(x, 4), round(y, 4)] for x, y in fina.coords])
    return _sen_orfos(cruas)


def _sen_orfos(liñas: list[list[list[float]]], curto_km: float = 12.0,
               lonxe_km: float = 3.0) -> list[list[list[float]]]:
    """Bota os anacos curtos que non tocan nada.

    Son os camiños que **non levan a ningures**: dous quilómetros de liña
    a corenta e sete de calquera outro trazo. Non son etapas nin
    variantes, son restos da dixitalización, e no mapa lense como un
    camiño que empeza no monte e remata no monte.

    Só cae o que cumpre as dúas: ser curto E estar illado. Un anaco curto
    que empalma con outro é un enlace lexítimo e queda; un anaco longo e
    illado é un camiño de seu (o Interior portugués empeza en Farminhão,
    a douscentos quilómetros do resto) e tamén queda."""
    def sep(a, b):
        return math.hypot((b[0] - a[0]) * 111.32 * math.cos(math.radians(a[1])),
                          (b[1] - a[1]) * 110.57)
    saida = []
    for i, l in enumerate(liñas):
        if _km(l) >= curto_km:
            saida.append(l)
            continue
        veciño = min(
            (sep(ex, p) for ex in (l[0], l[-1])
             for j, o in enumerate(liñas) if j != i for p in (o[0], o[-1])),
            default=9e9)
        if veciño <= lonxe_km:
            saida.append(l)
    return saida


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    agora = dt.datetime.now(dt.timezone.utc)
    # Baixar as 1.073 etapas leva media hora larga. Se xa están baixadas,
    # `--de-bronze` reconstrúe o debuxo desde elas sen tocar a rede: as
    # decisións de estilo próbanse moitas veces e a fonte non cambia.
    de_bronze = "--de-bronze" in sys.argv
    if de_bronze:
        caixas = sorted(x for x in BRONZE.glob("*") if (x / "catalogo.json").exists())
        if not caixas:
            print("  x non hai nada baixado en data/bronze/cnig-caminos")
            return 1
        caixa = caixas[-1]
        cat = json.loads((caixa / "catalogo.json").read_text(encoding="utf-8"))
        print(f"  desde bronze: {caixa.name}", flush=True)
    else:
        caixa = BRONZE / agora.strftime("%Y-%m-%dT%H%M%SZ")
        caixa.mkdir(parents=True, exist_ok=True)
        cat = catalogo()
        (caixa / "catalogo.json").write_text(
            json.dumps(cat, ensure_ascii=False, indent=1), encoding="utf-8")
    total = sum(len(c["etapas"]) for c in cat)
    print(f"  {len(cat)} camiños oficiais · {total} etapas no catálogo",
          flush=True)

    # Só se baixa o que se vai debuxar: os camiños con clase e os outros
    # oficiais de España. Os ramais franceses van co gris.
    por_clase: dict[str, list[list[list[float]]]] = {}
    contas: dict[str, int] = {}
    baixadas = fallos = 0
    for c in cat:
        cod = c["cod"]
        clase = CLASE_DE_CODIGO.get(cod)
        if clase is None:
            clase = "outros" if cod.startswith(PREFIXO_FRANCIA) else "espana"
        contas[clase] = contas.get(clase, 0) + 1
        for et in c["etapas"]:
            dest = caixa / f"{cod}_{et['f']}"
            try:
                if de_bronze:
                    cru = dest.read_bytes()
                else:
                    cru = _pedir(DESCARGA + et["id"])
                baixadas += 1
            except Exception as e:  # noqa: BLE001
                fallos += 1
                print(f"    x {cod} {et['f']}: {e}", flush=True)
                continue
            if not de_bronze:
                dest.write_bytes(cru)
            for l in liñas_do_kml(cru):
                por_clase.setdefault(clase, []).append(l)
            if not de_bronze:
                time.sleep(0.15)
        print(f"  {cod} {clase:16s} {len(c['etapas']):3d} etapas · "
              f"{c['nome'][:44]}", flush=True)

    print(f"\n  {baixadas} etapas baixadas · {fallos} fallos", flush=True)
    if fallos > baixadas * 0.02:
        # Un camiño con etapas que faltan é un camiño con ocos, que é o
        # problema que se viña arranxar: mellor non publicalo así.
        print("  x demasiadas etapas sen baixar: non se escribe nada")
        return 1

    feats, sen_cartografar = [], []
    for clase, anacos in sorted(por_clase.items()):
        finos = simplificar(anacos)
        quilometros = round(sum(_km(a) for a in finos))
        if quilometros < MINIMO_KM:
            sen_cartografar.append({"c": clase, "km": quilometros})
            continue
        feats.append({
            "type": "Feature",
            "properties": {"c": clase, "km": quilometros,
                           "relacions": contas.get(clase, 0)},
            "geometry": {"type": "MultiLineString", "coordinates": finos},
        })
        print(f"  {clase:16s} {quilometros:6,} km · {len(finos):4d} tramos",
              flush=True)

    SAIDA.write_text(json.dumps({
        "type": "FeatureCollection",
        "fonte": "Centro Nacional de Información Geográfica (IGN), camiños "
                 "de Santiago etapa a etapa, revisados co Consejo Jacobeo",
        "atribucion": "CC BY 4.0 scne.es",
        "consultado": agora.date().isoformat(),
        "sen_cartografar": sen_cartografar,
        "features": feats,
    }, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"  → {SAIDA.name}: {SAIDA.stat().st_size // 1024:,} kB", flush=True)

    (caixa / "manifesto.json").write_text(json.dumps({
        "fonte": "cnig-camsan",
        "licenza": "compatible CC BY 4.0 (Orde FOM/2807/2015)",
        "atribucion": "CC BY 4.0 scne.es",
        "catalogo": CATALOGO,
        "caminos": len(cat), "etapas": total, "baixadas": baixadas,
        "ingerido_o": agora.isoformat(timespec="seconds"),
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
