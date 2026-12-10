"""
Os lugares que non son un máis.

Este atlas serve oitenta mil bens catalogados e trece mil setecentas fichas
da veciñanza, e trátaos todos igual. Pero Galicia non é unha chaira de
puntos equivalentes: hai unha catedral que leva mil anos recibindo xente
que veu andando desde Francia, hai unha muralla romana enteira, e hai
catorce mil hórreos. Os tres importan, e non importan igual.

Faltaba un sitio onde se vise iso.

## Que fai que un lugar sexa destacado, e por que son dúas cousas

**Que alguén o declarase.** Patrimonio da Humanidade, Ben de Interese
Cultural, sitio Ramsar, reserva da biosfera. Isto non é unha opinión: é un
acto administrativo publicado, con data e con boletín. Ou está declarado ou
non.

**Canta xente escribiu sobre el.** En cantas edicións lingüísticas da
Wikipedia hai un artigo sobre ese lugar. Tampouco é unha opinión: é un
reconto. Non mide beleza nin importancia, mide atención.

**As dúas cousas non se suman.** Non hai unha puntuación de destaque, porque
non hai maneira honesta de dicir cantas Wikipedias vale unha declaración de
BIC. A declaración ordena por chanzos e o reconto ordena dentro de cada
chanzo. Quen mira sabe sempre cal das dúas cousas está a ver.

## De onde sae

De Wikidata, que xa é fonte rexistrada e verificada aquí, e que é CC0.

**E non de UNESCO**, aínda que sexa a orixe do dato do Patrimonio da
Humanidade. As condicións do seu servizo de sindicación din literalmente que
non se pode modificar o contido e que republicar require autorización
escrita previa. Iso é un ND de feito, e este proxecto exclúe ND: é a mesma
regra que deixou fóra o mapa de escolas de indianos do CCG (ADR-0120).

O feito de que a Muralla de Lugo sexa Patrimonio da Humanidade non é de
ninguén. A base de datos de UNESCO si. Así que o feito tómase de onde está
libre, e ligamos a UNESCO como quen ligaría a calquera fonte.

## O que NON entra aquí, e é a propósito

**Os xacementos arqueolóxicos.** Castros e petróglifos teñen ficha en
Wikidata e teñen coordenadas, e aquí non se serven con elas: §25 e ADR-0014.
Un mapa de castros sen escavar é un mapa para quen vai con detector de
metais, e a este proxecto non lle corresponde publicalo aínda que o dato
estea libre. Cóntanse e non se sitúan, como xa se fai cos 2.802 xacementos
de patrimoniogalego (ADR-0127).

Escribe `apps/web/public/datos/destacados.json`.
"""

from __future__ import annotations

import datetime as dt
import json
import time
from collections import defaultdict
from pathlib import Path

import httpx

from .alias import ine_vixente
from .imaxes import _fichas
from .fontes import RexistroFontes, fonte_utilizable

FONTE_ID = "wikidata"

UA = ("ArquivoNos/0.1 (proxecto de memoria territorial de Galicia; "
      "contacto: https://arquivonos.com)")
SPARQL = "https://query.wikidata.org/sparql"
PROVINCIAS = ["15", "27", "32", "36"]
INTENTOS = 4

# ── As clases de lugar ───────────────────────────────────────────────────
#
# O nome en galego é o que se le; o QID é o que se pregunta. Vanse por
# `P31/P279*`, así que unha «igrexa parroquial» entra por «igrexa» sen ter
# que enumerar as trinta subclases.
#
# `ponte` e `igrexa` quedan fóra a propósito: son trescentas cincuenta e
# varios miles. Non son destaques, son inventario, e xa están no catálogo
# de patrimonio. Meter aquí todo o que ten ficha convertería esta capa
# noutra capa de todo, que é exactamente o que non fai falta.
CLASES: dict[str, tuple[str, str]] = {
    # nome galego              QID          familia (decide o símbolo)
    "catedral":               ("Q2977",     "relixioso"),
    "mosteiro":               ("Q44613",    "relixioso"),
    "castelo":                ("Q23413",    "defensa"),
    "faro":                   ("Q39715",    "mar"),
    "praia":                  ("Q40080",    "mar"),
}

# Os espazos protexidos non entran por clase.
#
# «Espazo protexido» (Q473972) ten unha árbore de subclases enorme e a
# consulta non cabe: esgotaba os catro intentos e tamén os dez anacos. Aí non
# hai un servizo ocupado, hai unha consulta que pide de máis.
#
# Pero non fai falta: **un espazo protexido é, por definición, algo que
# alguén declarou**, e a consulta das declaracións xa os trae. Ademais tráeos
# mellor, porque di que declaración teñen. Un parque natural sen declaración
# non existe; un que a ten, entra por aí.

# Os xacementos: cóntanse, non se sitúan. A razón está na cabeceira.
#
# O QID importa e a primeira vez estaba mal. Púxenlle `Q1785071` pensando que
# era «castro», e `Q1785071` é **forte**: a exclusión non collía nada e o
# castro de San Cibrao de Las e o de Elviña saíron no mapa coas súas
# coordenadas, entrando pola porta das declaracións. Preguntándollo a
# Wikidata en vez de escribilo de memoria, o que hai é `Q839954`, sitio
# arqueolóxico, e en Ourense só xa son corenta.
ARQUEOLOXICO = "Q839954"

# ── Os chanzos da declaración ────────────────────────────────────────────
#
# Do máis alto ao máis baixo, e o nome é o que se le. O que non estea aquí
# entra como declarado sen chanzo: existe a declaración, non se ordena.
#
# Non hai puntuación. Un chanzo é o que é: quen o declarou e cando.
# Preguntados, non escritos de memoria. Escribinos de memoria a primeira vez
# e dous dos catro estaban mal: o Ben de Interese Cultural non é `Q1187811`
# senón `Q23712`, e o sitio Ramsar non é `Q1414947` senón `Q19683138`. Con
# eses dous mal, os 381 BIC de Galicia quedaban como «declarado» a secas.
CHANZOS = [
    ("Q9259", "Patrimonio da Humanidade"),
    ("Q43113623", "parte dun sitio do Patrimonio da Humanidade"),
    ("Q23712", "Ben de Interese Cultural"),
    ("Q19683138", "sitio Ramsar"),
    ("Q158454", "reserva da biosfera"),
    # A Lista Vermella non é un honor: é a lista do que está en perigo. Vai
    # aquí porque é unha declaración e porque este atlas xa ten unha
    # superficie para o que se cae.
    ("Q69873044", "na Lista Vermella do Patrimonio"),
]


def _preguntar(cliente: httpx.Client, consulta: str) -> list[dict]:
    """Unha consulta, con reintentos.

    WDQS falla de tres maneiras e as tres son «estou ocupado»: 502, conexión
    pechada a medias, e 200 cun JSON truncado. A última é a traizoeira,
    porque parece que foi ben.
    """
    for intento in range(1, INTENTOS + 1):
        try:
            r = cliente.get(SPARQL, params={"query": consulta, "format": "json"},
                            headers={"User-Agent": UA})
            r.raise_for_status()
            return r.json()["results"]["bindings"]
        except (httpx.HTTPError, json.JSONDecodeError) as e:
            if intento == INTENTOS:
                raise
            espera = 5 * 2 ** (intento - 1)
            print(f"      {type(e).__name__}, reintento {intento} "
                  f"de {INTENTOS - 1} en {espera} s", flush=True)
            time.sleep(espera)
    return []


def _preguntar_partindo(cliente: httpx.Client, facer, prefixo: str) -> list[dict]:
    """Pregunta pola provincia, e se non cabe, pregunta por dez.

    «Espazo protexido» ten unha árbore de subclases enorme e a consulta
    esgotaba os reintentos: aí non hai servizo ocupado, hai unha consulta
    que non cabe, e reintentala é pedir o mesmo esperando outra cousa.

    Partir sempre custaría catro veces máis peticións a un servizo público
    compartido, e a maioría das clases caben de sobra. Así que se parte
    **cando fai falta**: dez anacos polo terceiro díxito do código INE.
    """
    try:
        return _preguntar(cliente, facer(prefixo))
    except (httpx.HTTPError, json.JSONDecodeError):
        print(f"      {prefixo}: non cabe, pregúntase por dez", flush=True)
        saída: list[dict] = []
        for díxito in "0123456789":
            saída.extend(_preguntar(cliente, facer(prefixo + díxito)))
            time.sleep(0.4)
        return saída


def _ficheiro(fila: dict) -> str | None:
    """O nome do ficheiro de Commons, desde a URL que dá Wikidata.

    Wikidata devolve `http://commons.wikimedia.org/wiki/Special:FilePath/
    Torre%20de%20H%C3%A9rcules.jpg` e a API de Commons quere
    `File:Torre de Hércules.jpg`. Non se compón a URL da miniatura a man
    aínda que se poida: iso daría a foto **sen a licenza**, e publicar unha
    foto sen saber a súa licenza é apostar (é a mesma regra de `imaxes.py`).
    """
    v = fila.get("img", {}).get("value")
    if not v:
        return None
    from urllib.parse import unquote
    return "File:" + unquote(v.rsplit("/", 1)[-1]).replace("_", " ")


def _consulta_clase(qid: str, prefixo: str) -> str:
    return f"""
    SELECT ?item ?nome ?lat ?lon ?ine ?img (COUNT(DISTINCT ?sitio) AS ?w) WHERE {{
      ?mun wdt:P772 ?ine .
      FILTER(STRSTARTS(?ine, "{prefixo}"))
      ?item wdt:P131* ?mun ;
            wdt:P31/wdt:P279* wd:{qid} ;
            p:P625/psv:P625 ?co .
      FILTER NOT EXISTS {{ ?item wdt:P31/wdt:P279* wd:{ARQUEOLOXICO} }}
      ?co wikibase:geoLatitude ?lat ; wikibase:geoLongitude ?lon .
      OPTIONAL {{ ?item rdfs:label ?nome . FILTER(LANG(?nome) = "gl") }}
      OPTIONAL {{ ?item wdt:P18 ?img }}
      OPTIONAL {{ ?sitio schema:about ?item ; schema:isPartOf / wikibase:wikiGroup "wikipedia" }}
    }}
    GROUP BY ?item ?nome ?lat ?lon ?ine ?img
    """


def _consulta_declaracion(prefixo: str) -> str:
    """Todo o declarado, coas súas coordenadas e o seu reconto.

    Isto trae as catrocentas vinte e oito declaracións de BIC, as do
    Patrimonio da Humanidade, os sitios Ramsar, as reservas da biosfera e os
    espazos protexidos, todo dunha vez e coa mesma forma que as clases.
    """
    return f"""
    SELECT ?item ?nome ?lat ?lon ?ine ?des ?img (COUNT(DISTINCT ?sitio) AS ?w) WHERE {{
      ?mun wdt:P772 ?ine .
      FILTER(STRSTARTS(?ine, "{prefixo}"))
      ?item wdt:P131* ?mun ;
            wdt:P1435 ?des ;
            p:P625/psv:P625 ?co .
      FILTER NOT EXISTS {{ ?item wdt:P31/wdt:P279* wd:{ARQUEOLOXICO} }}
      ?co wikibase:geoLatitude ?lat ; wikibase:geoLongitude ?lon .
      OPTIONAL {{ ?item rdfs:label ?nome . FILTER(LANG(?nome) = "gl") }}
      OPTIONAL {{ ?item wdt:P18 ?img }}
      OPTIONAL {{ ?sitio schema:about ?item ;
                        schema:isPartOf / wikibase:wikiGroup "wikipedia" }}
    }}
    GROUP BY ?item ?nome ?lat ?lon ?ine ?des ?img
    """


def _consulta_sen_situar(prefixo: str) -> str:
    """Cantos xacementos hai en cada concello. Só cantos."""
    return f"""
    SELECT (COUNT(DISTINCT ?item) AS ?n) ?ine WHERE {{
      ?mun wdt:P772 ?ine .
      FILTER(STRSTARTS(?ine, "{prefixo}"))
      ?item wdt:P131* ?mun ; wdt:P31/wdt:P279* wd:{ARQUEOLOXICO} .
    }}
    GROUP BY ?ine
    """


def ingerir_destacados(raiz: Path, rexistro: RexistroFontes | None = None) -> dict:
    rexistro = rexistro or RexistroFontes.cargar()
    fonte_utilizable(rexistro[FONTE_ID])

    instante = dt.datetime.now(dt.timezone.utc)
    destino = (raiz / "data" / "bronze" / "wikidata-destacados"
               / instante.strftime("%Y-%m-%dT%H%M%SZ"))
    destino.mkdir(parents=True, exist_ok=True)

    lugares: dict[str, dict] = {}
    declaracions: dict[str, set[str]] = defaultdict(set)

    with httpx.Client(timeout=180.0, headers={"User-Agent": UA}) as c:
        for clase, (qid, familia) in CLASES.items():
            n_antes = len(lugares)
            for prov in PROVINCIAS:
                for fila in _preguntar_partindo(
                        c, lambda p, q=qid: _consulta_clase(q, p), prov):
                    q = fila["item"]["value"].rsplit("/", 1)[-1]
                    ine = ine_vixente(fila["ine"]["value"])
                    if len(ine) != 5:
                        continue
                    # Un lugar pode ser das dúas clases (unha catedral que
                    # tamén é mosteiro). Queda coa primeira, que é a máis
                    # específica pola orde da táboa.
                    if q in lugares:
                        continue
                    lugares[q] = {
                        "q": q,
                        "n": fila.get("nome", {}).get("value"),
                        "lon": round(float(fila["lon"]["value"]), 5),
                        "lat": round(float(fila["lat"]["value"]), 5),
                        "ine": ine,
                        "clase": clase,
                        "fam": familia,
                        "w": int(fila["w"]["value"]),
                        "img": _ficheiro(fila),
                    }
                time.sleep(0.5)
            print(f"    {clase}: {len(lugares) - n_antes}", flush=True)

        n_antes = len(lugares)
        for prov in PROVINCIAS:
            for fila in _preguntar_partindo(c, _consulta_declaracion, prov):
                q = fila["item"]["value"].rsplit("/", 1)[-1]
                declaracions[q].add(fila["des"]["value"].rsplit("/", 1)[-1])
                ine = ine_vixente(fila["ine"]["value"])
                if len(ine) != 5 or q in lugares:
                    continue
                lugares[q] = {
                    "q": q,
                    "n": fila.get("nome", {}).get("value"),
                    "lon": round(float(fila["lon"]["value"]), 5),
                    "lat": round(float(fila["lat"]["value"]), 5),
                    "ine": ine,
                    # Sen clase física coñecida. O que se sabe del é que está
                    # declarado, e iso xa é o que hai que dicir.
                    "clase": "declarado",
                    "fam": "declarado",
                    "w": int(fila["w"]["value"]),
                    "img": _ficheiro(fila),
                }
            time.sleep(0.5)
        print(f"    declarados: {len(declaracions)} "
              f"({len(lugares) - n_antes} novos)", flush=True)

        # Aquí contábanse os xacementos por concello, e retírase.
        #
        # Non porque non se poida: porque **xa se contan tres veces**, e
        # mellor. O catálogo oficial dá 15.613, patrimoniogalego dá 2.802
        # (ADR-0127) e as dúas cifras están explicadas. Wikidata daría unha
        # cuarta, máis pequena e sen criterio de inclusión coñecido, e o
        # único que pode facer unha cuarta cifra do mesmo é contradicir ás
        # outras tres.
        #
        # O que si queda é a exclusión, que é o que importaba: ningún sitio
        # arqueolóxico entra neste ficheiro coas súas coordenadas.

    # ── O chanzo de cada lugar ───────────────────────────────────────────
    orde = {q: i for i, (q, _) in enumerate(CHANZOS)}
    nomes = dict(CHANZOS)
    sen_nome = 0
    for q, lugar in lugares.items():
        des = declaracions.get(q, set())
        meus = sorted((orde[d] for d in des if d in orde))
        lugar["dec"] = nomes[CHANZOS[meus[0]][0]] if meus else (
            "declarado" if des else None)
        lugar["chanzo"] = meus[0] if meus else (len(CHANZOS) if des else None)
        if not lugar["n"]:
            sen_nome += 1

    # ── A foto de cada un ────────────────────────────────────────────────
    #
    # Wikidata di **cal** é a foto e non di baixo que licenza está. A licenza
    # vive en Commons e vai ficheiro a ficheiro: hai fotos en dominio
    # público, en CC0, en CC BY e en CC BY-SA, e a atribución que pide cada
    # unha é distinta. Compoñer a URL da miniatura a man daría a imaxe sen
    # nada diso, e publicar unha foto sen saber a súa licenza é apostar.
    #
    # Reutilízase `_fichas` de `imaxes.py`, que xa fai exactamente isto para
    # as fotografías de concello: miniatura, autor, licenza e páxina de
    # orixe, en lotes de cincuenta.
    titulos = sorted({x["img"] for x in lugares.values() if x.get("img")})
    print(f"    {len(titulos)} fotos que pedirlle a Commons a súa licenza",
          flush=True)
    with httpx.Client(timeout=60.0, headers={"User-Agent": UA}) as c:
        fichas = _fichas(c, titulos)

    con_foto = sen_licenza = 0
    for x in lugares.values():
        f = fichas.get(x.get("img") or "")
        # Sen licenza declarada non se serve a foto. Non é prudencia
        # excesiva: é a diferenza entre citar e coller.
        if not f or not f.get("lic"):
            if x.get("img"):
                sen_licenza += 1
            x["foto"] = None
        else:
            x["foto"] = {"min": f["min"], "lic": f["lic"],
                         "autor": f.get("autor"), "pax": f.get("pax")}
            con_foto += 1
        x.pop("img", None)
    print(f"    {con_foto} coa súa foto e a súa licenza · "
          f"{sen_licenza} descartadas por non declarala", flush=True)

    # ── A segunda rede da exclusión arqueolóxica ─────────────────────────
    #
    # `FILTER NOT EXISTS` contra `sitio arqueolóxico` sacou os cinco castros
    # máis coñecidos de Galicia (Santa Trega, Viladonga, Baroña, Elviña, San
    # Cibrao de Las) e **deixou tres dentro**: o da Saceda, o de Armeá e o de
    # Santa María de Cervantes. Non é un fallo do filtro: eses tres non están
    # clasificados como sitio arqueolóxico en Wikidata.
    #
    # E aí está o problema de fondo: **a clasificación é allea**. Se a regra
    # dependese só dela, un descoido de calquera editor de Wikidata publica
    # un xacemento. Unha regra de §25 non pode depender diso.
    #
    # Así que hai unha segunda rede polo nome. É burda, e a propósito: neste
    # lado do erro non pasa nada. Deixar fóra por precaución un sitio que non
    # era un xacemento custa un punto nun mapa; publicar un que si o era
    # custa un xacemento.
    PALABRAS = ("castro ", "castros ", "petróglifo", "petroglifo", "mámoa",
                "mamoa", "medorra", "dolmen", "anta ", "necrópole",
                "xacemento", "campamento romano", "mina romana")
    def é_xacemento(nome: str) -> bool:
        # Só polo principio do nome, e non por dentro.
        #
        # Mirando por dentro, a rede levaba o castelo de Castro Caldelas e a
        # fortaleza de Castro de Amarante, que son castelos visitables e con
        # aparcadoiro: alí «Castro» é o topónimo do concello, non o que hai.
        # «Castro» é dos topónimos máis comúns de Galicia, así que dentro do
        # nome non significa nada.
        #
        # Polo principio si: «castro de Armeá» empeza polo que é.
        n = nome.lower()
        for artigo in ("o ", "a ", "os ", "as "):
            if n.startswith(artigo):
                n = n[len(artigo):]
        return any(n.startswith(p) for p in PALABRAS)

    pola_rede = [x for x in lugares.values() if x["n"] and é_xacemento(x["n"])]
    for x in pola_rede:
        del lugares[x["q"]]
    if pola_rede:
        print(f"    {len(pola_rede)} retirados pola rede do nome: "
              + ", ".join(x["n"] for x in pola_rede[:4]), flush=True)

    # Un lugar sen nome en galego non se pode ensinar: o que se vería é un
    # QID. Non se inventa unha tradución.
    listos = [x for x in lugares.values() if x["n"]]
    listos.sort(key=lambda x: (x["chanzo"] if x["chanzo"] is not None else 99,
                               -x["w"], x["n"]))

    (destino / "lugares.json").write_text(
        json.dumps(list(lugares.values()), ensure_ascii=False), encoding="utf-8")

    saida = raiz / "apps" / "web" / "public" / "datos" / "destacados.json"
    saida.write_text(json.dumps({
        "actualizado": instante.date().isoformat(),
        "fonte": "Wikidata (ligazón, non afirmación — ADR-0003)",
        "licenza": "CC0",
        "nota": ("A declaración é un acto administrativo publicado. O reconto "
                 "de Wikipedias é atención, non importancia. Non se suman."),
        "sen_situar": ("Ningún sitio arqueolóxico entra aquí, nin sequera os "
                       "que están declarados: un mapa de xacementos é un mapa "
                       "para quen vai con detector de metais. Cóntanse noutro "
                       "sitio e non se sitúan."),
        "clases": {k: v[1] for k, v in CLASES.items()},
        "chanzos": [n for _, n in CHANZOS],
        "lugares": listos,
    }, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    manifesto = {
        "fonte": "wikidata-destacados",
        "ingerido_o": instante.isoformat(timespec="seconds"),
        "lugares": len(listos),
        "con_foto": sum(1 for x in listos if x.get("foto")),
        "sen_nome_en_galego": sen_nome,
        "con_declaracion": sum(1 for x in listos if x["dec"]),
    }
    (destino / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifesto
