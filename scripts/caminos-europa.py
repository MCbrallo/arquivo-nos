"""
Os camiños de Santiago de Europa enteira, desde OpenStreetMap.

O ficheiro oficial (`caminos.geojson`, do IDEG) son os tramos DECLARADOS
BIC en Galicia, e tres deles son só o termo municipal de Santiago: como
mapa dos camiños é un mapa de expedientes. O que a xente chama «os
camiños» é a rede enteira, de Lisboa a Xacobsthal, e esa rede está
cartografada en OpenStreetMap como relacións `route=pilgrimage`.

## A fonte, e o que esixe

OpenStreetMap, vía a API pública de Overpass. Licenza ODbL 1.0: esixe
atribución («© OpenStreetMap contributors») e que unha base de datos
derivada se comparta igual. Aquí non se mestura con ningunha outra base:
o ficheiro de saída é OSM só, coa atribución dentro e na capa que o
debuxa. A política de uso de Overpass admite consultas puntuais coma
esta (unha por reconstrución, non un rastrexo).

## Que entra e que non

Entra toda relación `route=pilgrimage` de Europa occidental cuxo nome
di que é do apóstolo: santiago, compostela, jakob, jacob, jacques,
xacobeo, st james. NON entran a Via Francigena (vai a Roma), o Olavsweg
(a Trondheim) nin ningunha peregrinación que non sexa xacobea: filtrase
polo nome, e o que non casa quedou fóra a propósito.

## As clases

Cada camiño recoñecido leva a súa clase, que é a que pinta a cor e a
lenda: francés (co aragonés, que é a súa póla de Somport), inglés,
portugués, portugués da costa, do norte, primitivo, Vía da Prata (co
sanabrés e o mozárabe, que desembocan nela), de inverno, Fisterra e
Muxía. O resto da rede europea (Le Puy, Tours, Vézelay, Arles, os
Jakobswege alemáns e suízos...) vai como «outros», nun ton neutro: no
mapa importa DE ONDE veñen, non distinguir cada variante local.

A xeometría simplifícase con Douglas-Peucker. Aquí pódese: un camiño
non comparte fronteira con ninguén (a regra de non simplificar é para
os lindes veciños).

Escribe `apps/web/public/datos/caminos-europa.geojson` e garda a
resposta crúa en `data/bronze/osm-caminos/<data>/` co seu manifesto.
"""

from __future__ import annotations

import datetime as dt
import json
import math
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
BRONZE = RAIZ / "data" / "bronze" / "osm-caminos"
SAIDA = RAIZ / "apps" / "web" / "public" / "datos" / "caminos-europa.geojson"

ESPELLOS = [
    "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
    "https://overpass.kumi.systems/api/interpreter",
    "https://overpass-api.de/api/interpreter",
]

# En DÚAS fases, porque pedir todo dunha vez tumbou os espellos con 504:
# primeiro só os identificadores (barato), despois a xeometría por lotes,
# cunha pausa entre lote e lote que é o que a política de uso de Overpass
# chama xogar limpo.
#
# OLLO á etiquetaxe: `route=pilgrimage` NON existe na práctica (dúas
# relacións no planeta enteiro; a primeira versión disto pedíaa e volveu
# con cero). Os camiños van como rutas de sendeirismo co nome do
# apóstolo: `route=hiking|foot|walking`, e o nome é o que di que son
# xacobeas. Pídese o planeta enteiro sen caixa (o filtro por caixa sobre
# relacións é o que afogaba o servidor) e Europa recórtase despois, ao
# procesar.
#
# E OLLO ao segundo fallo que isto xa cometeu: os camiños españois
# principais non levan «Santiago» no nome. «Camino del Norte», «Camino
# Primitivo», «Vía de la Plata» quedaran TODOS fóra do primeiro filtro, e
# a rede saíu con Alemaña enteira e sen Asturias. Por iso hai dúas
# consultas: unha polo apóstolo e outra polos nomes propios das rutas.
# `route` E `superroute`: as catro vías francesas (Podiensis, Turonensis,
# Lemovicensis, Tolosana) son superrutas que conteñen os GR por etapas, e
# esixir `type=route` deixounas fóra DÚAS veces: Francia saía baleira
# mentres o bronce tiña as súas variantes locais.
RUTA = '["type"~"^(route|superroute)$"]["route"~"^(hiking|foot|walking|pilgrimage)$"]'
FILTRO_APOSTOLO = (RUTA +
    '["name"~"jakob|jacob|jacques|santiag|compostel|xacob|james",i]')
# «cami(n|ñ)o» e non «camino»: o Camiño de Inverno e o de Fisterra están
# en OSM co seu nome galego, e a primeira pasada disto perdeunos por un ñ.
FILTRO_RUTAS = (RUTA + '["name"~"'
    "cami(n|ñ)o del? norte|cami(n|ñ)o de la costa|cami(n|ñ)o primitivo|"
    "cami(n|ñ)o ingl|cami(n|ñ)o portugu|caminho portugu|"
    "caminho (central|da costa)|cami(n|ñ)o franc|"
    "v[ií]a de la plata|cami(n|ñ)o sanabr|cami(n|ñ)o de inv(i)?erno|"
    "cami(n|ñ)o (de )?(fisterra|finisterre|mux)|cami(n|ñ)o moz[aá]rabe|"
    "cami(n|ñ)o aragon|cami(n|ñ)o del? baztan|cami(n|ñ)o de madrid|"
    "cami(n|ñ)o de levante|cami(n|ñ)o olvidado|cami(n|ñ)o del salvador|"
    "cami(n|ñ)o vasco|cami(n|ñ)o lebaniego|cami(n|ñ)o vadiniense|"
    "ruta d(el|o) mar de arousa|"
    # As catro vías históricas francesas levan nome latino en OSM, e sen
    # elas Francia saía BALEIRA nun mapa que existe para ensinar de onde
    # veñen os camiños. O camí catalán vai en catalán.
    "via podiensis|via turonensis|via lemovicensis|via tolosana|"
    "cam[ií] de sant jaume" + '",i]')
CONSULTAS_IDS = [
    f"[out:json][timeout:300];relation{FILTRO_APOSTOLO};out ids;",
    f"[out:json][timeout:300];relation{FILTRO_RUTAS};out ids;",
]
LOTE = 40

# Europa: o que cae fóra (un «Caminho de Santiago» do Brasil, se o hai)
# recórtase polas coordenadas do primeiro punto de cada tramo.
LON = (-12.0, 25.0)
LAT = (34.5, 60.0)

# Os nove camiños que chegan a Santiago están, por definición, na
# Península. Sen esta guarda o «Camiño Inglés» collía tamén dous camiños
# ingleses DE INGLATERRA («Finchale Camino Inglés, Durham to Escomb»),
# que levan o mesmo nome porque van cara a Santiago pero non son o camiño
# que sae de Ferrol: un terzo dos puntos da clase estaban en Durham.
IBERICAS = {"frances", "portugues", "portugues_costa", "ingles", "norte",
            "primitivo", "prata", "inverno", "fisterra", "espana"}
IBERIA_LAT = 44.6
IBERIA_LON = 4.0

# Por debaixo disto non hai camiño que debuxar, senón un anaco solto que
# alguén cartografou e nada máis.
MINIMO_KM = 20

XACOBEO = re.compile(
    r"jakob|jacob|jacques|santiag|compostel|xacob|james|"
    r"cami[nñ]o del? norte|cami[nñ]o de la costa|cami[nñ]o primitivo|"
    r"cami[nñ]o ingl|cami[nñ]o portugu|caminho portugu|"
    r"caminho (central|da costa)|cami[nñ]o franc|"
    r"v[ií]a de la plata|cami[nñ]o sanabr|cami[nñ]o de inv(i)?erno|"
    r"cami[nñ]o (de )?(fisterra|finisterre|mux)|cami[nñ]o moz[aá]rabe|"
    r"cami[nñ]o aragon|cami[nñ]o del? baztan|cami[nñ]o de madrid|"
    r"cami[nñ]o de levante|cami[nñ]o olvidado|cami[nñ]o del salvador|"
    r"cami[nñ]o vasco|cami[nñ]o lebaniego|cami[nñ]o vadiniense|"
    r"ruta d(el|o) mar de arousa|"
    r"via podiensis|via turonensis|via lemovicensis|via tolosana|"
    r"cam[ií] de sant jaume", re.I)

# A orde importa: a primeira que casa manda, así que o específico vai
# antes do xenérico («portugués da costa» antes ca «portugués»).
CLASES: list[tuple[str, re.Pattern[str]]] = [
    ("ingles", re.compile(r"ingl[eé]s|english", re.I)),
    ("portugues_costa", re.compile(r"(portugu[eê]s.*costa)|(costa.*portugu)|coastal", re.I)),
    ("portugues", re.compile(r"portugu|caminho", re.I)),
    ("primitivo", re.compile(r"primitiv", re.I)),
    ("inverno", re.compile(r"inverno|invierno", re.I)),
    ("fisterra", re.compile(r"fisterra|finisterre|mux[ií]a", re.I)),
    ("prata", re.compile(r"prata|plata|sanabr|moz[aá]rabe", re.I)),
    ("norte", re.compile(r"\bnorte\b|de la costa|c[oô]te cantabrique|k[üu]stenweg", re.I)),
    ("frances", re.compile(r"franc[eé]s|french|aragon[eé]s|roncesvalles|navarro", re.I)),
    # ── As catro vías históricas de Francia ───────────────────────────────
    #
    # Estaban TODAS no saco gris, e esa é a razón de que o mapa amosase
    # unha arañeira en Alemaña e case nada en Francia: `XACOBEO` si as
    # traía da rede, pero aquí non había patrón que as recoñecese, así que
    # os seus vinte mil puntos remataban en «outros», debuxados co gris
    # dos camiños locais.
    #
    # Son as inscritas pola UNESCO en 1998 como «Camiños de Santiago de
    # Compostela en Francia», e cada unha ten o seu GR: 655 Turonensis,
    # 654 Lemovicensis, 65 Podiensis, 653 Tolosana.
    ("turonensis", re.compile(r"turonensis|voie de tours|\bgr\s?655", re.I)),
    ("lemovicensis", re.compile(r"lemovicensis|v[ée]zelay|\bgr\s?654", re.I)),
    ("podiensis", re.compile(r"podiensis|le puy|\bgr\s?65\b", re.I)),
    ("tolosana", re.compile(r"tolosana|arles|piemont pyr|\bgr\s?653", re.I)),
    # ── Os outros camiños oficiais de España ──────────────────────────────
    #
    # Non pasan por Galicia, así que non son ningún dos nove de arriba,
    # pero son camiños recoñecidos e non «outros de Europa»: o Vasco do
    # Interior, o Olvidado, o do Sueste, o de Madrid, o de Levante, o do
    # Salvador, o Baztanés e o Lebaniego.
    ("espana", re.compile(
        r"vasco|olvidad|sureste|sudeste|de madrid|levante|salvador|"
        r"bazt[aá]n|lebaniego|vadiniense|mar de arousa|catal[aá]n|"
        r"cam[ií] de sant jaume|ebro|jacobeo del ebro", re.I)),
]


def clase_de(nome: str) -> str:
    for cid, rx in CLASES:
        if rx.search(nome):
            return cid
    return "outros"


def pedir_overpass(consulta: str) -> dict:
    datos = urllib.parse.urlencode({"data": consulta}).encode("utf-8")
    ultimo: Exception | None = None
    for espello in ESPELLOS:
        for intento in range(2):
            try:
                pedido = urllib.request.Request(
                    espello, data=datos,
                    headers={"User-Agent":
                             "arquivo-nos (https://arquivonos.com)"})
                with urllib.request.urlopen(pedido, timeout=600) as r:
                    return json.loads(r.read())
            except Exception as e:  # noqa: BLE001 — reintenta e cambia de espello
                ultimo = e
                print(f"  fallou {espello} (intento {intento + 1}): {e}", flush=True)
                time.sleep(8)
    raise SystemExit(f"ningún espello respondeu: {ultimo}")


def _xeom_por_lotes(ids: list[int], etiqueta: str) -> list[dict]:
    saida: list[dict] = []
    for i in range(0, len(ids), LOTE):
        anaco = ids[i:i + LOTE]
        consulta = (f"[out:json][timeout:300];"
                    f"relation(id:{','.join(map(str, anaco))});out geom qt;")
        d = pedir_overpass(consulta)
        saida.extend(e for e in d.get("elements", [])
                     if e.get("type") == "relation")
        print(f"  {etiqueta}: {min(i + LOTE, len(ids))}/{len(ids)}", flush=True)
        time.sleep(2)
    return saida


def baixar() -> dict:
    print("  fase 1: os identificadores …", flush=True)
    xuntos: set[int] = set()
    for consulta in CONSULTAS_IDS:
        xuntos |= {e["id"] for e in pedir_overpass(consulta).get("elements", [])
                   if e.get("type") == "relation"}
        time.sleep(2)
    ids = sorted(xuntos)
    print(f"  {len(ids)} relacións xacobeas atopadas", flush=True)

    elementos = _xeom_por_lotes(ids, "fase 2")

    # As superrutas. Os chemins franceses non levan as vías dentro: son
    # relacións de relacións (o chemin contén os GR, e o GR os tramos), e
    # `out geom` non baixa aí. Sen este paso, Francia saía BALEIRA.
    # Séguese o grafo ata pechalo, con tope de profundidade por hixiene.
    vistos = {e["id"] for e in elementos}
    for fondura in range(3):
        fillos = sorted({
            m["ref"] for e in elementos for m in e.get("members", [])
            if m.get("type") == "relation" and m.get("ref") not in vistos})
        if not fillos:
            break
        print(f"  fase 3 (fondura {fondura + 1}): {len(fillos)} relacións fillas",
              flush=True)
        novos = _xeom_por_lotes(fillos, f"fase 3.{fondura + 1}")
        vistos |= {e["id"] for e in novos}
        vistos |= set(fillos)   # as que non volveron tampouco se repiten
        elementos.extend(novos)
    return {"elements": elementos}


def simplificar(anacos: list[list[list[float]]]) -> list[list[list[float]]]:
    """Xunta os tramos que se tocan e simplifica o resultado.

    O `linemerge` non é opcional: sen el cada vía de OSM queda como o seu
    anaco solto, e despois do Douglas-Peucker moitos anacos son dous
    puntos que, vistos desde Europa enteira, se debuxan como un punteado
    en vez dun camiño. Xuntados primeiro, a liña é longa e a simplificación
    consérvaa continua."""
    from shapely.geometry import LineString, MultiLineString
    from shapely.ops import linemerge
    liñas = [LineString(a) for a in anacos if len(a) >= 2]
    if not liñas:
        return []
    xunto = linemerge(MultiLineString(liñas))
    partes = list(xunto.geoms) if hasattr(xunto, "geoms") else [xunto]
    saida = []
    for liña in partes:
        # Un anaco solto de douscentos metros non é un camiño: é o que
        # queda cando en OSM falta a vía que o unía co seguinte. Debuxalo
        # é o que fai que un trazado apareza CORTADO no mapa, así que os
        # cachos illados de menos dun quilómetro non se serven.
        #
        # `linemerge` xa xuntou o que se toca, de xeito que cada parte de
        # aquí é unha compoñente conexa enteira: descartar unha non parte
        # ningún camiño pola metade, quita un residuo.
        if _km(liña.coords) < 1.0:
            continue
        fina = liña.simplify(0.002, preserve_topology=False)
        saida.append([[round(x, 4), round(y, 4)] for x, y in fina.coords])
    return saida


def _km(coords) -> float:
    """Lonxitude aproximada en quilómetros, para xulgar se un anaco é un
    camiño ou un residuo. Chega con equirectangular: aquí decídese entre
    douscentos metros e mil, non se mide unha etapa."""
    ps = list(coords)
    t = 0.0
    for (x1, y1), (x2, y2) in zip(ps, ps[1:]):
        dx = (x2 - x1) * 111.32 * math.cos(math.radians((y1 + y2) / 2))
        dy = (y2 - y1) * 110.57
        t += math.hypot(dx, dy)
    return t


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    # `--de-bronze` reprocesa a última colleita sen volver pedir nada:
    # cambiar a simplificación non é motivo para volver á rede.
    if "--de-bronze" in sys.argv:
        caixas = sorted(BRONZE.glob("*/resposta.json"))
        if not caixas:
            raise SystemExit("non hai bronze do que reprocesar")
        print(f"  reprocesando {caixas[-1].parent.name}", flush=True)
        d = json.loads(caixas[-1].read_text(encoding="utf-8"))
    else:
        d = baixar()
    rels = [e for e in d.get("elements", []) if e.get("type") == "relation"]
    print(f"  {len(rels)} relacións xacobeas", flush=True)

    agora = dt.datetime.now(dt.timezone.utc)
    caixa = BRONZE / agora.strftime("%Y-%m-%dT%H%M%SZ")
    caixa.mkdir(parents=True, exist_ok=True)
    (caixa / "resposta.json").write_text(
        json.dumps(d, ensure_ascii=False), encoding="utf-8")

    # Clasifícanse as relacións CO NOME xacobeo, e cada unha arrastra o seu
    # grafo enteiro de fillas (os chemins franceses son relacións de
    # relacións). Unha filla que é ela mesma un camiño con nome procésase
    # como tal e non se repite; as vías dedúplicanse por clase, que un GR
    # compartido por dous chemins é o mesmo GR.
    indice = {e["id"]: e for e in rels}
    tops = [r for r in rels if XACOBEO.search(r.get("tags", {}).get("name") or "")]
    ids_tops = {r["id"] for r in tops}
    por_clase: dict[str, list[list[list[float]]]] = {}
    vias_por_clase: dict[str, set[int]] = {}
    contas: dict[str, int] = {}
    for rel in tops:
        c = clase_de(rel["tags"]["name"])
        contas[c] = contas.get(c, 0) + 1
        vistas = vias_por_clase.setdefault(c, set())
        pila, percorridas = [rel["id"]], set()
        while pila:
            rid = pila.pop()
            if rid in percorridas:
                continue
            percorridas.add(rid)
            r = indice.get(rid)
            if not r:
                continue
            for m in r.get("members", []):
                if m.get("type") == "relation":
                    if m.get("ref") not in ids_tops:
                        pila.append(m["ref"])
                    continue
                if m.get("type") != "way" or not m.get("geometry"):
                    continue
                ref = m.get("ref")
                if ref in vistas:
                    continue
                vistas.add(ref)
                p0 = m["geometry"][0]
                if not (LON[0] <= p0["lon"] <= LON[1]
                        and LAT[0] <= p0["lat"] <= LAT[1]):
                    continue
                if c in IBERICAS and (p0["lat"] > IBERIA_LAT
                                      or p0["lon"] > IBERIA_LON):
                    continue
                por_clase.setdefault(c, []).append(
                    [[p["lon"], p["lat"]] for p in m["geometry"]])

    feats = []
    # As clases que quedan nun anaco solto: en OSM ese camiño non está
    # cartografado, e debuxar dous quilómetros soltos como se fose a Vía
    # Tolosana enteira sería mentir sobre o que hai. Dise cal falta, que é
    # a norma da casa: o baleiro dise.
    sen_cartografar: list[dict] = []
    for c, anacos in sorted(por_clase.items()):
        finos = simplificar(anacos)
        quilometros = round(sum(_km(a) for a in finos))
        if quilometros < MINIMO_KM:
            sen_cartografar.append({"c": c, "km": quilometros,
                                    "relacions": contas.get(c, 0)})
            print(f"  {c:<16} SEN CARTOGRAFAR en OSM ({quilometros} km soltos)",
                  flush=True)
            continue
        feats.append({
            "type": "Feature",
            "properties": {"c": c, "relacions": contas.get(c, 0),
                           "km": quilometros},
            "geometry": {"type": "MultiLineString", "coordinates": finos},
        })
        puntos = sum(len(a) for a in finos)
        print(f"  {c:<16} {contas.get(c, 0):>4} relacións · {quilometros:,} km"
              f" · {puntos:,} puntos", flush=True)

    xeo = {
        "type": "FeatureCollection",
        "atribucion": "© OpenStreetMap contributors · ODbL",
        "consultado": agora.date().isoformat(),
        "sen_cartografar": sen_cartografar,
        "features": feats,
    }
    SAIDA.write_text(json.dumps(xeo, ensure_ascii=False, separators=(",", ":")),
                     encoding="utf-8")
    kb = SAIDA.stat().st_size // 1024
    print(f"  → {SAIDA.name}: {kb:,} kB", flush=True)

    (caixa / "manifesto.json").write_text(json.dumps({
        "fonte": "osm-overpass",
        "licenza": "ODbL 1.0",
        "atribucion": "© OpenStreetMap contributors",
        "relacions": len(rels),
        "clases": contas,
        "consultas": CONSULTAS_IDS,
        "ingerido_o": agora.isoformat(timespec="seconds"),
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
