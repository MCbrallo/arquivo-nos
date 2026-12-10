"""
O ALPI: como se falaba Galicia en 1934, aldea por aldea.

## Por que este e non o ALGa

O ALGa é mellor atlas e é máis novo, pero os seus datos por punto quedaron
impresos en papel: o índice en liña só di en que volume está cada mapa (ver
`alga.py` e o ADR-0068). O ALPI, en cambio, está na base de datos do CSIC
**resposta por resposta e punto por punto**, en ortografía e en alfabeto
fonético.

Aníbal Otero percorreu Galicia entre 1934 e 1935 facendo estas enquisas.
Preguntaba en castelán e anotaba o que lle contestaban. Cando pregunta polo
arco da vella, cincuenta e tantas persoas contéstanlle catorce cousas
distintas: «arco de vella» no norte, «arco das vellas» no sur, e «marco de
vella» en Santa Comba, en Palas de Rei e na Agolada. Iso é unha isoglosa, e
non hai que debuxala: sae soa.

## O que dá exactamente

- **53 puntos** en territorio galego, dos 435 peninsulares.
- **102 preguntas** publicadas, de fonética, morfosintaxe e léxico.
- Cada resposta co seu punto, en ortografía e en AFI.

Só se serve a Galicia administrativa. O ALPI tamén enquisou o galego exterior
de Asturias, o Bierzo e Seabra, pero decidir cales daqueles puntos son do
dominio galego é unha clasificación lingüística que non nos toca facer, e o
mapa da plataforma remata na fronteira administrativa de todos os xeitos.

## Como se colle

A aplicación de consulta ignora os filtros de zona e provincia: pídaslle o
que lle pidas, devolve os 435 puntos. Así que se pide unha vez por pregunta
e fíltrase aquí. Son 102 peticións.

Os valores non están no texto da táboa senón dentro de `<input readonly>`,
que é por onde se escapan se un le a táboa como texto.

## Licenza

Do aviso legal do portal, literal: «Se permite exclusivamente el uso no
comercial de la información obtenida en este portal, entendiendo como tal el
que no conlleva aprovechamiento económico directo, indirecto o diferido,
siempre que se cite el portal.» Este proxecto é non comercial e cita.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import html as _html
import json
import re
import time
from collections import defaultdict
from pathlib import Path

import httpx

from .fontes import RexistroFontes, fonte_utilizable

FONTE_ID = "alpi-csic"
UA = ("ArquivoNos/0.1 (proxecto de memoria territorial de Galicia; "
      "contacto: https://arquivonos.com)")
BASE = "http://alpi.csic.es/consultaALPI"
AGARDA = 1.5  # o seu robots.txt non pide nada, pero é unha base de 1935

# As catro provincias galegas, tal e como as escribe o ALPI (que usa a forma
# castelá de entón, e nalgunha ficha a galega).
PROVINCIAS = {
    "La Coruña": "A Coruña", "A Coruña": "A Coruña",
    "Lugo": "Lugo", "Pontevedra": "Pontevedra",
    "Orense": "Ourense", "Ourense": "Ourense",
}


# ── Onde está cada punto ─────────────────────────────────────────────────
#
# Corenta e cinco dos cincuenta e tres casan sós contra o noso rexistro:
# levan o nome dun concello, ou dunha parroquia que só existe unha vez nesa
# provincia. Os oito que quedan resólvense **a man e con proba**, porque
# adiviñar onde está un punto é inventar a metade dun mapa dialectal.
#
# `certeza` di ata onde chega a proba, e a interface amósao:
#   segura   — hai un documento que o di, ou o nome non admite outra lectura
#   probable — a mellor lectura do que hai, pero sen documento que a peche
PUNTOS_A_MAN: dict[str, dict] = {
    "112.1": {
        "busca": ("15", "muros"), "tipo": "concello", "certeza": "segura",
        "razon": "O artigo de Sousa sobre as enquisas galegas chámalle «Muros "
                 "(112bis)». É o concello de Muros; o «.1» é como a base de "
                 "datos garda o «bis».",
    },
    "103": {
        "busca": ("15", "oleiros (santa maria)"), "tipo": "parroquia",
        "certeza": "segura",
        "razon": "É a única parroquia de Oleiros advocada a Santa María. As "
                 "outras dúas de Galicia con ese nome, en Ribeira e en "
                 "Toques, son de San Martiño.",
    },
    "112": {
        "busca": ("15", "lavacolla, a"), "tipo": "entidade", "certeza": "probable",
        "razon": "Hai dúas Lavacollas na Coruña, a de Santiago e unha aldea "
                 "de Outes. Escóllese a de Santiago pola secuencia das "
                 "enquisas, que vai de Boimorto (111) a Rois (113) pasando "
                 "por alí, e porque a zona de Outes xa a cobren Muros "
                 "(112bis) e Rois. Non hai documento que o peche.",
    },
    "114": {
        "busca": ("27", "covas (san xoan)"), "tipo": "parroquia", "certeza": "segura",
        "razon": "Navarro Tomás escríbelle a Otero: «Ya he visto que en Covas "
                 "recogió usted en cambio bastantes términos locales de "
                 "pesca». Covas de Viveiro está no mar; a outra Covas de "
                 "Lugo, en Baralla, está na montaña.",
    },
    "116": {
        "busca": ("27", "ferreira (santa maria)"), "tipo": "parroquia",
        "certeza": "segura",
        "razon": "O propio nome do punto di «do Valadouro», e no concello do "
                 "Valadouro hai unha soa Ferreira, que ademais é a vila.",
    },
    "120": {
        "busca": ("27", "san pedro de neiro (san pedro)"), "tipo": "parroquia",
        "certeza": "segura",
        "razon": "O artigo nomea o punto 120 como «San Pedro de Neiro», que "
                 "é parroquia da Fonsagrada.",
    },
    "127": {
        "busca": ("27", "san clodio de ribas de sil (san clodio)"),
        "tipo": "parroquia", "certeza": "probable",
        "razon": "Hai dous San Clodio en Lugo. Escóllese o de Ribas de Sil "
                 "porque é vila cabeceira de concello (e Espinosa escribe que "
                 "os puntos eran, salvo excepción, concellos) e porque se "
                 "enquisou cinco días despois de Sober, que está ao lado. O "
                 "outro, San Clodio de Aguiar, é unha parroquia pequena de "
                 "Outeiro de Rei, lonxe. Non hai documento que o peche.",
    },
    "129": {
        "busca": ("36", "bandeira, a"), "tipo": "entidade", "certeza": "segura",
        "razon": "Espinosa escribe a lista de Pontevedra: «Con excepción de "
                 "Chapa-Bandeira todos son Ayuntamientos». Chapa e A Bandeira "
                 "están as dúas en Silleda.",
    },
}


# Cantos glifos de fonte se tiraron. Non se cala: dise no manifesto.
GLIFOS_TIRADOS = {"n": 0}


def _limpar(t: str) -> str:
    """Limpa marcado, e tira os glifos que non son caracteres.

    A aplicación do CSIC serve a transcrición cunha fonte propia, e algúns
    signos veñen na **zona de uso privado** de Unicode (U+E000 a U+F8FF).
    Iso non é un carácter: é un oco de glifo que só significa algo coa
    fonte que o debuxou, e nós non a temos. Na pantalla saían como
    cadradiños no medio dunha palabra, e alguén que ve un cadradiño non
    pensa «á fonte fáltalle este signo»: pensa que o dato está roto.

    Son nove respostas de cinco mil oitocentas corenta e tres, todas na
    transcrición fonética e ningunha na forma ortográfica. Tíranse, e a
    conta queda no manifesto para que non desapareza en silencio."""
    t = _html.unescape(re.sub(r"<[^>]+>", " ", t))
    return re.sub(r"\s+", " ", sen_glifos(t)).strip()


def sen_glifos(t: str) -> str:
    """Tira os puntos de código da zona de uso privado.

    Aplícase dúas veces a propósito: aquí, ao analizar, para que o bronce
    novo naza limpo; e outra vez ao servir, porque o bronce que xa está
    baixado leva os glifos dentro e o que se serve ten que saír limpo sen
    ter que volver molestar ao CSIC."""
    limpo = re.sub(r"[-󰀀-􏿿]", "", t or "")
    if limpo != (t or ""):
        GLIFOS_TIRADOS["n"] += len(t) - len(limpo)
    return limpo


def preguntas(c: httpx.Client) -> list[str]:
    """As preguntas publicadas. Descóbrense, non se escriben a man."""
    saida: set[str] = set()
    for letra in "abcdefghijklmnopqrstuvwxyz":
        r = c.get(f"{BASE}/consulta/search.php", params={"q": letra})
        r.encoding = "utf-8"
        saida.update(x.strip() for x in r.text.splitlines() if x.strip())
    return sorted(saida)


def _consultar(c: httpx.Client, pregunta: str) -> list[dict]:
    """As respostas de todos os puntos a unha pregunta."""
    r = c.post(f"{BASE}/general.php?ini=1", data={
        "cuestionario": "", "radio_zona": "zona", "zona": "",
        "radio_provincia": "", "provincia": "", "lugar": "",
        "pregunta": pregunta, "num_pregunta": "", "ipa": "", "orto": "",
    })
    r.encoding = "utf-8"
    h = r.text
    i = h.find('id="unica"')
    if i < 0:
        return []
    j = h.find("</table>", i)
    saida = []
    for f in re.findall(r"<tr[^>]*>(.*?)</tr>", h[i:j], re.S):
        celas = re.findall(r"<td[^>]*>(.*?)</td>", f, re.S)
        if len(celas) < 7:
            continue
        punto = _limpar(celas[1])
        if not punto or punto.startswith("Cuest"):
            continue
        # «100 Sismundi» → código 100, nome Sismundi. O código pode levar
        # decimal: o punto 112bis do papel gárdase aquí como «112.1».
        m = re.match(r"([\d.]+)\s+(.*)$", punto)
        codigo, nome = (m.group(1), m.group(2).strip()) if m else ("", punto)
        orto = re.search(r'name="orto"[^>]*value="([^"]*)"', f)
        ipa = re.search(r'name="ipa"[^>]*value="([^"]*)"', f)
        saida.append({
            "punto": codigo, "lugar": nome,
            "provincia": _limpar(celas[3]),
            "pregunta": pregunta,
            "orto": _html.unescape(orto.group(1)).strip() if orto else "",
            "afi": _html.unescape(ipa.group(1)).strip() if ipa else "",
        })
    return saida


def _chan(t: str) -> str:
    """Sen acentos, sen artigo diante e sen a coma do inverso do rexistro."""
    import unicodedata
    t = "".join(c for c in unicodedata.normalize("NFD", (t or "").lower())
                if unicodedata.category(c) != "Mn")
    for a in ("a ", "o ", "as ", "os "):
        if t.startswith(a):
            t = t[len(a):]
    return t.strip()


def _rexistro_de_lugares(raiz: Path) -> dict:
    """Concellos, parroquias e entidades, indexados por provincia e nome."""
    from shapely.geometry import shape

    web = raiz / "apps" / "web" / "public" / "datos"
    cc = json.loads((web / "atlas" / "concellos.json").read_text(encoding="utf-8"))
    cent = json.loads((web / "atlas" / "centroides.json").read_text(encoding="utf-8"))
    ents = json.loads((web / "entidades-indice.json").read_text(encoding="utf-8"))

    concellos: dict = {}
    for ine, v in cc.items():
        concellos.setdefault((ine[:2], _chan(v["n"])), []).append(ine)
    entidades: dict = {}
    for nome, _nn, _conc, ine, lon, lat in ents:
        chave = _chan(nome.split(", ")[0]) if ", " in nome else _chan(nome)
        entidades.setdefault((ine[:2], chave), []).append((nome, ine, lon, lat))
        entidades.setdefault((ine[:2], _chan(nome)), []).append((nome, ine, lon, lat))
    parroquias: dict = {}
    for g in sorted((web / "parroquias").glob("*.geojson")):
        for ft in json.loads(g.read_text(encoding="utf-8"))["features"]:
            n = ft["properties"].get("n", "")
            p = shape(ft["geometry"]).representative_point()
            fila = (n, g.stem, round(p.x, 5), round(p.y, 5))
            parroquias.setdefault((g.stem[:2], _chan(n.split(" (")[0])), []).append(fila)
            parroquias.setdefault((g.stem[:2], _chan(n)), []).append(fila)
    return {"cc": cc, "cent": cent, "concellos": concellos,
            "entidades": entidades, "parroquias": parroquias}


def xeolocalizar(raiz: Path, puntos: list[dict]) -> list[dict]:
    """Cada punto de enquisa, no sitio onde está de verdade.

    Levanta se algún queda sen resolver. Un mapa dialectal ao que lle falta
    un punto non é un mapa dialectal ao que lle falta un punto: é un mapa
    que engana, porque o oco parece ausencia de dato e é ausencia de traballo.
    """
    R = _rexistro_de_lugares(raiz)
    prov = {"A Coruña": "15", "Lugo": "27", "Ourense": "32", "Pontevedra": "36"}
    saida, sen_resolver = [], []

    for p in puntos:
        pv = prov[p["provincia"]]
        man = PUNTOS_A_MAN.get(p["punto"])
        if man:
            chave = man["busca"]
            fonte = {"concello": R["concellos"], "parroquia": R["parroquias"],
                     "entidade": R["entidades"]}[man["tipo"]]
            achado = fonte.get(chave)
            if not achado:
                sen_resolver.append(f"{p['punto']} {p['lugar']} (excepción sen casar)")
                continue
            if man["tipo"] == "concello":
                ine = achado[0]
                lon, lat = R["cent"][ine]
                onde = R["cc"][ine]["n"]
            else:
                onde, ine, lon, lat = achado[0]
            certeza, razon = man["certeza"], man["razon"]
        else:
            conc = R["concellos"].get((pv, _chan(p["lugar"])), [])
            par = R["parroquias"].get((pv, _chan(p["lugar"])), [])
            ent = R["entidades"].get((pv, _chan(p["lugar"])), [])
            if conc:
                ine = conc[0]
                propia = [x for x in ent if x[1] == ine]
                nas_par = [x for x in par if x[1] == ine]
                if propia:
                    onde, _i, lon, lat = propia[0]
                elif nas_par:
                    onde, _i, lon, lat = nas_par[0]
                else:
                    lon, lat = R["cent"][ine]
                    onde = R["cc"][ine]["n"]
            elif len({x[1] for x in par}) == 1:
                onde, ine, lon, lat = par[0]
            elif len({x[1] for x in ent}) == 1:
                onde, ine, lon, lat = ent[0]
            else:
                sen_resolver.append(f"{p['punto']} {p['lugar']} ({p['provincia']})")
                continue
            certeza, razon = "segura", ""

        saida.append({
            "punto": p["punto"], "lugar": p["lugar"], "onde": onde,
            "ine": ine, "concello": R["cc"].get(ine, {}).get("n", ine),
            "lon": round(float(lon), 5), "lat": round(float(lat), 5),
            "certeza": certeza, "razon": razon,
        })

    if sen_resolver:
        raise RuntimeError(
            "puntos do ALPI sen situar, engádeos a PUNTOS_A_MAN con proba:\n  "
            + "\n  ".join(sen_resolver))
    return saida


def servir(raiz: Path, galegas: list[dict], puntos: list[dict]) -> dict:
    """O ficheiro que le o mapa: os puntos situados e as respostas por punto.

    Ordénase por concepto e non por punto porque a interface pregunta
    sempre o mesmo: «amósame onde se di cada cousa».
    """
    situados = xeolocalizar(raiz, puntos)
    validos = {p["punto"] for p in situados}

    por_pregunta: dict[str, dict[str, list]] = defaultdict(dict)
    for x in galegas:
        if x["punto"] not in validos or not (x["orto"] or x["afi"]):
            continue
        # Un punto pode dar máis dunha forma para o mesmo concepto, e iso
        # non é un erro: é que alí dise das dúas maneiras.
        por_pregunta[x["pregunta"]].setdefault(x["punto"], [])
        forma = [sen_glifos(x["orto"]), sen_glifos(x["afi"])]
        if forma not in por_pregunta[x["pregunta"]][x["punto"]]:
            por_pregunta[x["pregunta"]][x["punto"]].append(forma)

    conceptos = []
    for preg in sorted(por_pregunta):
        respostas = por_pregunta[preg]
        formas = {f[0] for v in respostas.values() for f in v if f[0]}
        conceptos.append({"c": preg, "n": len(respostas),
                          "v": len(formas), "r": respostas})

    web = raiz / "apps" / "web" / "public" / "datos"
    ruta = web / "alpi.json"
    ruta.write_text(json.dumps({
        "actualizado": dt.date.today().isoformat(),
        "fonte": "Atlas Lingüístico de la Península Ibérica (ALPI)",
        "atribucion": "Atlas Lingüístico de la Península Ibérica (ALPI) · CSIC",
        "url_fonte": "http://www.alpi.csic.es/",
        "clase_evidencia": "obra_academica",
        "licenza": "Uso non comercial citando o portal, segundo o seu aviso legal.",
        "enquisa": {
            "quen": "Aníbal Otero Álvarez",
            "cando": "1934 e 1935",
            "puntos": len(situados),
            "nota": "Otero percorreu el só practicamente todo o territorio "
                    "galego. Preguntaba en castelán e anotaba o que lle "
                    "contestaban, en ortografía e en alfabeto fonético. En "
                    "1936 acusárono de espionaxe polos signos fonéticos dos "
                    "seus cadernos e condenárono a morte; conmutáronlle a "
                    "pena e saíu do cárcere en 1941.",
        },
        "aviso": "Cada punto é unha persoa entrevistada nun lugar, non o "
                 "concello enteiro. Dous puntos van marcados como probables "
                 "porque o seu nome existe dúas veces na provincia: a razón "
                 "de cada un vai na súa ficha.",
        "puntos": situados,
        "conceptos": conceptos,
    }, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    return {
        "puntos_situados": len(situados),
        "puntos_probables": sum(1 for p in situados if p["certeza"] != "segura"),
        "conceptos_servidos": len(conceptos),
        "servido_kb": ruta.stat().st_size // 1024,
    }


def ingerir_alpi(raiz: Path, rexistro: RexistroFontes | None = None,
                 agarda: float = AGARDA) -> dict:
    rexistro = rexistro or RexistroFontes.cargar()
    fonte_utilizable(rexistro[FONTE_ID])

    instante = dt.datetime.now(dt.timezone.utc)
    destino = raiz / "data" / "bronze" / FONTE_ID / instante.strftime("%Y-%m-%dT%H%M%SZ")
    destino.mkdir(parents=True, exist_ok=True)

    filas: list[dict] = []
    with httpx.Client(timeout=240.0, follow_redirects=True,
                      headers={"User-Agent": UA,
                               "Referer": f"{BASE}/form_cons.php"}) as c:
        c.get(f"{BASE}/form_cons.php")           # abre sesión
        pregs = preguntas(c)
        print(f"  {len(pregs)} preguntas publicadas", flush=True)
        for i, p in enumerate(pregs, 1):
            try:
                lote = _consultar(c, p)
            except Exception as e:
                print(f"    «{p}» fallou: {type(e).__name__}", flush=True)
                continue
            filas.extend(lote)
            if i % 20 == 0 or i == len(pregs):
                print(f"    {i}/{len(pregs)} · {len(filas):,} respostas",
                      flush=True)
            time.sleep(agarda)

    bruto = destino / "respostas.jsonl"
    bruto.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n"
                             for x in filas), encoding="utf-8")

    galegas = [x for x in filas if x["provincia"] in PROVINCIAS]
    puntos = {}
    for x in galegas:
        puntos.setdefault(x["punto"], {
            "punto": x["punto"], "lugar": x["lugar"],
            "provincia": PROVINCIAS[x["provincia"]],
        })
    (destino / "puntos-galegos.json").write_text(
        json.dumps(sorted(puntos.values(), key=lambda p: p["punto"]),
                   ensure_ascii=False, indent=1), encoding="utf-8")

    manifesto = servir(raiz, galegas, sorted(puntos.values(),
                                             key=lambda p: p["punto"]))
    manifesto |= {
        "fonte": FONTE_ID,
        "ingerido_o": instante.isoformat(timespec="seconds"),
        "preguntas": len({x["pregunta"] for x in filas}),
        "respostas_totais": len(filas),
        "respostas_galegas": len(galegas),
        "puntos_galegos": len(puntos),
        "puntos_totais": len({x["punto"] for x in filas}),
        "glifos_de_fonte_tirados": GLIFOS_TIRADOS["n"],
        "sha256": hashlib.sha256(bruto.read_bytes()).hexdigest(),
    }
    (destino / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifesto
