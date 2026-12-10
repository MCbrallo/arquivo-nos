"""
As imaxes de cada concello, desde Wikimedia Commons.

A plataforma sabía moito e non ensinaba case nada. Tiña 463 mapas antigos e
42 debuxos de seres míticos; de Cambados non tiña unha soa fotografía, e
Commons ten 179 —incluída a Festa do Albariño— coa súa licenza declarada
ficheiro a ficheiro.

**Como se atopa a categoría de cada concello.** Non polo nome, que é o erro
de sempre: por Wikidata. Os concellos galegos son `P31 = Q2276925` (ollo:
NON `Q2074737`, que é o tipo xenérico español e devolve os 6.213 municipios
de España con só dous galegos), e levan o código INE en `P772` e a categoría
de Commons en `P373`. **312 dos 313** teñen as dúas cousas.

**Un nivel de subcategorías, e non máis.** A árbore de Commons é fonda e
mestura: baixando dous niveis desde «Ourense» acábase en fotos de Brasil. Un
nivel dá o que interesa —Culture of X, History of X, Festa do Albariño,
Historical images of X— e segue sendo do concello.

**A licenza vai peza a peza.** Commons non ten unha licenza: ten unha por
ficheiro, e algunhas son restritivas. Gárdase a de cada imaxe e a ficha
amósaa. Sen iso, publicar unha foto é apostar.
"""

from __future__ import annotations

import datetime as dt
import json
import re
import time
from pathlib import Path
from urllib.parse import quote

import httpx

from .fontes import RexistroFontes, fonte_utilizable

FONTE_ID = "wikimedia-commons-imaxes"
UA = ("ArquivoNos/0.1 (proxecto de memoria territorial de Galicia; "
      "contacto: https://arquivonos.com)")
COMMONS = "https://commons.wikimedia.org/w/api.php"
SPARQL = "https://query.wikidata.org/sparql"

# Cantas imaxes se gardan por concello. Non é o que hai: é o que cabe nunha
# ficha sen convertela nun scroll infinito.
POR_CONCELLO = 24
# Cantas por tema, para que unha subcategoría enorme non se coma o resto.
POR_TEMA = 6

# O nome da subcategoría di de que vai. Tradúcese a un tema propio para que
# a ficha poida agrupar sen depender do inglés de Commons.
TEMAS = [
    (r"^(Festa|Festas|Festival|Fiestas|Carnival|Entroido)", "festas"),
    (r"^(Culture|Cultural|Music|Museums?)\b", "cultura"),
    (r"^(History|Historical images|Old )", "historia"),
    (r"^(Architecture|Buildings|Churches|Chapels|Bridges|Castles|Pazos)\b", "arquitectura"),
    (r"^(Nature|Beaches|Rivers|Mountains|Fauna|Flora|Trees)\b", "natureza"),
    (r"^(Food|Cuisine|Gastronom|Wine|Wines)\b", "gastronomia"),
    (r"^(People|Persons)\b", "persoas"),
    (r"^(Maps?|Cartograph)", "mapas"),
    (r"^(Parishes|Geography|Villages)\b", "lugares"),
]


# O que NON é unha imaxe do lugar aínda que estea na súa categoría: gráficos
# de resultados electorais, escudos, bandeiras e mapas de situación. A
# primeira versión disto ensinaba «2003-Abegondo eleccions municipais.png»
# como retrato do concello, que é exactamente o contrario do que se busca.
RUIDO = re.compile(
    r"(eleccións?|eleccions|elecciones|resultados|escudo|bandeira|bandera|"
    r"coat of arms|flag|location map|localización|situación|logo|diagrama|"
    r"gráfic|grafic|chart|pyramid|pirámide)",
    re.I,
)
# As fotografías adoitan ser JPEG; os debuxos e gráficos, PNG ou SVG.
FOTO = re.compile(r"\.(jpe?g)$", re.I)


def _puntuar(titulo: str, tema: str) -> int:
    """Canto merece esta peza aparecer. Máis alto, mellor.

    Non é un criterio estético: é distinguir unha fotografía do lugar dun
    diagrama de barras. Se todo puntuase igual, a orde alfabética decidiría,
    e alfabeticamente «2003-…» gaña sempre.
    """
    p = 0
    if FOTO.search(titulo):
        p += 10
    if RUIDO.search(titulo):
        p -= 20
    # Xa hai unha mapoteca con 463 mapas: aquí os mapas contan menos.
    if tema == "mapas":
        p -= 5
    if tema in ("festas", "cultura", "historia", "gastronomia"):
        p += 4
    return p


def _tema(subcategoria: str) -> str:
    for patron, nome in TEMAS:
        if re.match(patron, subcategoria, re.I):
            return nome
    return "outras"


def _categorias_por_ine(c: httpx.Client) -> dict[str, str]:
    """INE → categoría de Commons, desde Wikidata.

    `Q2276925` é «concello de Galicia». Usar o tipo español devolve 6.213
    municipios dos que só dous son galegos: comprobado, e custou tres
    intentos descubrilo.
    """
    consulta = """SELECT ?ine ?cat WHERE {
      ?c wdt:P31 wd:Q2276925 ; wdt:P772 ?ine ; wdt:P373 ?cat .
    }"""
    r = c.get(SPARQL, params={"query": consulta, "format": "json"})
    r.raise_for_status()
    return {
        x["ine"]["value"].zfill(5): x["cat"]["value"]
        for x in r.json()["results"]["bindings"]
    }


def _membros(c: httpx.Client, categoria: str, tipo: str, limite: int = 60) -> list[str]:
    r = c.get(COMMONS, params={
        "action": "query", "list": "categorymembers",
        "cmtitle": f"Category:{categoria}", "cmtype": tipo,
        "cmlimit": limite, "format": "json",
    })
    if r.status_code != 200:
        return []
    return [x["title"] for x in r.json().get("query", {}).get("categorymembers", [])]


def _fichas(c: httpx.Client, titulos: list[str]) -> dict[str, dict]:
    """Miniatura, autor e LICENZA de cada ficheiro, en lotes de 50."""
    saida: dict[str, dict] = {}
    for i in range(0, len(titulos), 50):
        lote = titulos[i : i + 50]
        r = c.get(COMMONS, params={
            "action": "query", "titles": "|".join(lote),
            "prop": "imageinfo", "iiprop": "url|extmetadata",
            "iiurlwidth": 420, "format": "json",
        })
        if r.status_code != 200:
            continue
        for pax in r.json().get("query", {}).get("pages", {}).values():
            ii = (pax.get("imageinfo") or [{}])[0]
            if not ii.get("thumburl"):
                continue
            meta = ii.get("extmetadata") or {}
            def campo(k):
                v = (meta.get(k) or {}).get("value")
                return re.sub(r"<[^>]+>", "", v).strip() if isinstance(v, str) else None
            saida[pax["title"]] = {
                # Sen o rabo de seguimento.
                #
                # Commons devolve a miniatura con
                # `?utm_source=…&utm_campaign=imageinfo&utm_content=thumbnail`
                # pegado. Non fai falta para nada e neste proxecto está
                # prohibido: `orfos.py` falla ante calquera `utm_` desde que
                # a clave de Europeana se filtrou 17.661 veces por un
                # `utm_campaign=<clave>` que ninguén escribira, que se
                # copiara dunha resposta (ADR-0116).
                #
                # A regra non distingue de quen é o rabo, e fai ben: o día
                # que se distinga, alguén copiará outro que si leva algo.
                "min": ii["thumburl"].split("?")[0],
                "pax": ii.get("descriptionurl"),
                "lic": campo("LicenseShortName"),
                "autor": (campo("Artist") or "")[:80] or None,
                "data": (campo("DateTimeOriginal") or "")[:10] or None,
            }
        time.sleep(0.15)
    return saida


def ingerir_imaxes(
    raiz: Path,
    rexistro: RexistroFontes | None = None,
    limite: int | None = None,
    continuar: bool = True,
) -> dict:
    rexistro = rexistro or RexistroFontes.cargar()
    fonte_utilizable(rexistro[FONTE_ID])

    instante = dt.datetime.now(dt.timezone.utc)
    destino = raiz / "data" / "bronze" / FONTE_ID / instante.strftime("%Y-%m-%dT%H%M%SZ")
    destino.mkdir(parents=True, exist_ok=True)
    web = raiz / "apps" / "web" / "public" / "datos"
    saida_dir = web / "imaxes"
    saida_dir.mkdir(exist_ok=True)

    concellos = {
        e["ine"]: e["n"]
        for e in json.loads((web / "indice.json").read_text(encoding="utf-8"))
        if e["tipo"] == "concello"
    }

    with httpx.Client(timeout=120.0, headers={"User-Agent": UA}) as c:
        cats = _categorias_por_ine(c)
        (destino / "categorias.json").write_text(
            json.dumps(cats, ensure_ascii=False), encoding="utf-8"
        )
        pendentes = [i for i in sorted(concellos) if i in cats]
        if limite:
            pendentes = pendentes[:limite]

        resumo: dict[str, dict] = {}
        ruta_resumo = web / "imaxes-resumo.json"
        if continuar and ruta_resumo.exists():
            resumo = json.loads(ruta_resumo.read_text(encoding="utf-8")).get("por_concello", {})
            if resumo:
                print(f"    (retomando: xa había {len(resumo)} concellos)", flush=True)

        sen_imaxes = []
        for n, ine in enumerate(pendentes, 1):
            if ine in resumo:
                continue
            cat = cats[ine]
            # Ficheiros directos, e despois un nivel de subcategorías.
            grupos: dict[str, list[str]] = {"outras": _membros(c, cat, "file", 30)}
            for sub in _membros(c, cat, "subcat", 40):
                nome = sub[9:]                      # quita "Category:"
                tema = _tema(nome)
                ficheiros = _membros(c, nome, "file", 20)
                if ficheiros:
                    grupos.setdefault(tema, []).extend(ficheiros)

            # Repártese o teito entre temas para que unha subcategoría enorme
            # non deixe fóra a todas as demais, e dentro de cada tema
            # escóllese polo que merece, non pola orde alfabética.
            escollidos: list[tuple[str, str]] = []
            for tema, titulos in grupos.items():
                ordenados = sorted(titulos, key=lambda t: -_puntuar(t, tema))
                for t in ordenados[:POR_TEMA]:
                    if _puntuar(t, tema) > -10 and len(escollidos) < POR_CONCELLO * 2:
                        escollidos.append((tema, t))
            escollidos.sort(key=lambda x: -_puntuar(x[1], x[0]))
            if not escollidos:
                sen_imaxes.append(concellos[ine])
                resumo[ine] = {"n": 0}
                continue

            fichas = _fichas(c, [t for _, t in escollidos])
            pezas = []
            for tema, titulo in escollidos:
                f = fichas.get(titulo)
                if not f:
                    continue
                pezas.append({"t": titulo[5:], "tema": tema, **f})
                if len(pezas) >= POR_CONCELLO:
                    break

            (saida_dir / f"{ine}.json").write_text(
                json.dumps({"cat": cat, "pezas": pezas}, ensure_ascii=False,
                           separators=(",", ":")),
                encoding="utf-8",
            )
            resumo[ine] = {"n": len(pezas)}
            if n % 20 == 0 or n == len(pendentes):
                _gardar_resumo(ruta_resumo, instante, resumo)
                print(f"    {n}/{len(pendentes)} concellos · "
                      f"{sum(v['n'] for v in resumo.values()):,} imaxes", flush=True)
            time.sleep(0.2)

    _gardar_resumo(ruta_resumo, instante, resumo)
    manifesto = {
        "fonte": FONTE_ID,
        "ingerido_o": instante.isoformat(timespec="seconds"),
        "concellos_con_categoria": len(cats),
        "concellos_procesados": len(resumo),
        "imaxes": sum(v["n"] for v in resumo.values()),
        "sen_imaxes": sen_imaxes,
    }
    (destino / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return manifesto


def _gardar_resumo(ruta: Path, instante: dt.datetime, resumo: dict) -> None:
    ruta.write_text(json.dumps({
        "actualizado": instante.date().isoformat(),
        "fonte": "Wikimedia Commons — imaxes por concello",
        "atribucion": "Wikimedia Commons · cada imaxe coa súa licenza e autoría",
        "clase_evidencia": "evidencia_documental",
        "nota": "Imaxes da categoría de Commons de cada concello e das súas "
                "subcategorías, un nivel. A licenza vai peza a peza: Commons "
                "non ten unha licenza única e algunhas son restritivas.",
        "por_concello": dict(sorted(resumo.items())),
    }, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
