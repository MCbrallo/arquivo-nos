"""
Censos municipais do INE desde 1842 — a estatística máis antiga dispoñible.

A aplicación «Alteraciones de los municipios en los Censos de Población
desde 1842» do INE devolve, por municipio, TODOS os censos: 1842, 1857,
1860, 1877, 1887, 1897, 1900, 1910, 1920, 1930, 1940, 1950, 1960, 1970,
1981, 1991, 2001, 2011 e 2021, con poboación de feito, de dereito e
fogares, MÁIS as denominacións históricas do municipio en cada censo.

Acceso comprobado o 2026-07-29:
  · robots.txt do INE non exclúe /intercensal
  · GET intercensal.do?search=3&codigoProvincia=PP&codigoMunicipio=MMM
  · reutilización permitida polo aviso legal do INE (CC BY-SA no pé)

Vaise con pausa entre peticións: 313 consultas a un servizo pensado para
persoas. A serie canónica é a POBOACIÓN DE DEREITO (residente); onde falta
(1857/1860 nalgúns concellos) cáese á de feito e márcase.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import html as html_mod
import json
import re
import time
from pathlib import Path

import httpx

from .alias import ALIAS_INE
from .fontes import RexistroFontes, fonte_utilizable

FONTE_ID = "ine-censos-1842"
UA = "ArquivoNos/0.1 (proxecto de memoria territorial de Galicia; contacto: https://arquivonos.com)"
PAUSA_S = 0.4


def _codigos(raiz: Path) -> list[str]:
    base = raiz / "data" / "bronze" / "ideg-limites-administrativos"
    lotes = sorted(p for p in base.glob("*") if p.is_dir() and not p.name.endswith("-puntos"))
    fc = json.loads((lotes[-1] / "concellos.geojson").read_text(encoding="utf-8"))
    vivos = sorted(f"{int(f['properties']['CODCONC']):05d}" for f in fc["features"])
    # E os extintos que compoñen os dous fusionados. O INE non publica serie
    # para un concello creado en 2013 ou en 2016, porque en 1842 non existía:
    # a súa páxina devolve 200 e vén baleira. Pero si publica a dos concellos
    # que se xuntaron, e a suma dos dous é o que hoxe ten ese territorio.
    return sorted(set(vivos) | set(ALIAS_INE))


def _compoñer(series: dict[str, dict],
              propias: dict[str, dict] | None = None) -> None:
    """Suma os extintos no concello vivo que os herdou, e engade o seu propio.

    Non se estima nada: súmanse dúas series reais ano a ano. Onde un dos dous
    non ten dato para un ano, o ano queda sen dato, porque a metade dunha
    suma non é a suma. E despois retíranse os extintos, que non son lugares
    que existan hoxe e non teñen que aparecer no atlas.

    A parte de `propias` é o arranxo dun oco que estivo á vista moito tempo:
    a suma dos extintos remata en 2011, porque en 2021 xa non existían, e
    Oza-Cesuras e Cerdedo-Cotobade quedaban cun «hoxe» de hai máis de dez
    anos. O INE si publica o censo de 2021 dos fusionados, na súa propia
    páxina e cunha soa columna. Os anos propios mandan sobre a suma: onde o
    concello ten cifra súa, a súa é a boa.
    """
    herdeiros: dict[str, list[str]] = {}
    for morto, vivo in ALIAS_INE.items():
        herdeiros.setdefault(vivo, []).append(morto)

    for vivo, mortos in herdeiros.items():
        partes = [series[m] for m in mortos if m in series]
        if len(partes) != len(mortos):
            continue                      # sen todas, non se compón
        anos = sorted(set().union(*(set(p["anos"]) for p in partes)))

        def suma(campo: str) -> list[int | None]:
            saida: list[int | None] = []
            for a in anos:
                vals = []
                for p in partes:
                    i = p["anos"].index(a) if a in p["anos"] else None
                    vals.append(None if i is None else p[campo][i])
                saida.append(None if any(v is None for v in vals) else sum(vals))
            return saida

        doc = {
            "anos": anos,
            "feito": suma("feito"),
            "dereito": suma("dereito"),
            "fogares": suma("fogares"),
            "nomes_historicos": sorted({n for p in partes
                                        for n in p.get("nomes_historicos", [])}),
            "composta_de": mortos,
            "nota_composicion": (
                "O INE non publica a serie histórica deste concello porque se "
                "creou cunha fusión: ata a fusión é a suma, ano a ano, das "
                "series dos concellos que se xuntaron. Desde ela son as "
                "cifras que o INE publica para el."
            ),
        }
        propia = (propias or {}).get(vivo)
        if propia:
            for j, a in enumerate(propia["anos"]):
                if a in doc["anos"]:
                    k = doc["anos"].index(a)
                    for campo in ("feito", "dereito", "fogares"):
                        doc[campo][k] = propia[campo][j]
                else:
                    doc["anos"].append(a)
                    for campo in ("feito", "dereito", "fogares"):
                        doc[campo].append(propia[campo][j])
            orde = sorted(range(len(doc["anos"])), key=lambda k: doc["anos"][k])
            doc["anos"] = [doc["anos"][k] for k in orde]
            for campo in ("feito", "dereito", "fogares"):
                doc[campo] = [doc[campo][k] for k in orde]
            doc["anos_propios"] = sorted(propia["anos"])
        series[vivo] = doc
    for morto in ALIAS_INE:
        series.pop(morto, None)


def _texto_plano(html: str) -> str:
    s = re.sub(r"<script.*?</script>", " ", html, flags=re.S)
    s = re.sub(r"<[^>]+>", "|", s)
    s = html_mod.unescape(s).replace("\xa0", " ")
    s = re.sub(r"\|+", "|", s)
    return re.sub(r"[ \t\r\n]+", " ", s)


def _fila(texto: str, etiqueta: str, n: int) -> list[int | None]:
    """Extrae os n valores que seguen a unha etiqueta de fila ('..' → None)."""
    i = texto.find(f"|{etiqueta}|")
    if i < 0:
        return []
    tokens = re.findall(r"\|\s*([0-9.]+|\.\.)\s*", texto[i:])
    out: list[int | None] = []
    for t in tokens[:n]:
        out.append(None if t == ".." else int(t.replace(".", "")))
    return out


def parsear(html: str, ine: str, minimo_anos: int = 10) -> dict | None:
    """Parsea a páxina dun municipio. Devolve None se non trae a súa táboa.

    `minimo_anos` é a rede que rexeita unha páxina rota: un concello normal
    publica dezanove censos e se saen tres é que cambiou a aplicación do
    INE. Pero un concello CREADO nunha fusión publica UN só censo, o de
    2021, e con el a rede tíñao por páxina rota. Para eses pídese cun.
    """
    texto = _texto_plano(html)
    if f"Municipio: {ine}" not in texto.replace(f"Municipio: {int(ine[2:])}", ""):
        # comprobación laxa; a estrita vén despois
        pass
    if f" {ine} " not in texto:
        return None

    # ── os anos, do encabezado e de ningún outro sitio ──────────────────
    #
    # Dous fallos nun, e o segundo levaba máis tempo aí có primeiro.
    #
    # **Un.** A expresión que busca anos corría sobre o documento enteiro, e
    # casaba tamén con valores das filas de datos: un concello con 1.969
    # fogares metía «1969» na lista de anos. Abegondo publicaba vinte e nove
    # anos, dez deles inventados así. Non se notaba porque `atlas-datos.py`
    # filtra despois contra a lista canónica de censos, pero `censos.json`
    # levaba a mentira dentro e calquera que o lera directamente collíaa.
    #
    # **Dous.** Cando un concello tivo unha alteración municipal, o INE
    # repite ese ano nunha segunda columna: unha co territorio de antes e
    # outra co de despois. Santiago ten vinte e unha columnas, con 1930 e
    # 1970 dúas veces. A versión anterior quitaba os repetidos **antes** de
    # emparellar, e despois collía os dezanove primeiros valores dunha fila
    # de vinte e un: desde o primeiro duplicado a serie enteira ía corrida
    # un censo e perdíanse os dous últimos. Santiago publicaba 90.188
    # habitantes en 2021 cando o real son 97.798.
    #
    # Agora: os anos sácanse **só do encabezado**, que é o que hai antes da
    # primeira fila de datos; emparéllanse por posición cos valores; e só
    # despois se quitan os repetidos, quedando co último, que é o do
    # territorio vixente.
    corte = texto.find("|Población de Hecho|")
    if corte < 0:
        corte = texto.find("|Población de Derecho|")
    if corte < 0:
        return None
    encabezado = texto[:corte]
    cru = [int(a) for a in re.findall(r"\|\s*(1[89]\d\d|20\d\d)\s*\|", encabezado)
           if 1842 <= int(a) <= 2100]
    if len(dict.fromkeys(cru)) < minimo_anos:
        return None

    def _serie(etiqueta: str) -> tuple[list[int], list[int | None]]:
        vals = _fila(texto, etiqueta, len(cru))
        vals = vals + [None] * (len(cru) - len(vals))
        por_ano: dict[int, int | None] = {}
        for a, v in zip(cru, vals):
            por_ano[a] = v          # o último gaña: é o territorio de hoxe
        return list(por_ano), [por_ano[a] for a in por_ano]

    anos, dereito = _serie("Población de Derecho")
    _, feito = _serie("Población de Hecho")
    _, fogares = _serie("Hogares")
    if len(anos) < minimo_anos:
        return None

    # denominacións históricas: "[1] En estos Censos se denominaba XXX"
    nomes = re.findall(r"En estos Censos se denominaba ([^|]+?)\s*\|", texto)

    return {
        "anos": anos,
        "feito": feito,
        "dereito": dereito,
        "fogares": fogares,
        "nomes_historicos": [n.strip() for n in nomes],
        "alteracions": alteracions(texto),
    }


# ── As alteracións de termo municipal ───────────────────────────────────
#
# ## Por que fai falla
#
# Vigo multiplicou por vinte e seis desde 1857, e non todo foi xente que
# naceu: en 1904 anexionou Bouzas e en 1941 Lavadores. A serie non o di, e a
# curva sobe igual nos dous casos. Sen isto, «medrou» e «anexionou» pintan
# idénticos, e non son o mesmo feito.
#
# **O dato non se corrixe: dise.** Repartir a poboación anexionada cara
# atrás sería inventar unha serie que ninguén publicou. O que se pode facer,
# e é o honesto, é marcar o ano no que o termo mudou e dicir por que.
#
# ## De onde sae
#
# Do propio INE, en prosa, ao pé da mesma páxina da que sae a serie: «Entre
# el Censo de 1910 y el anterior, crece el término del municipio porque
# incorpora a 36501 (Bouzas)». Non hai que ir a outra fonte nin cruzar nada.
#
# Trinta e nove dos 313 concellos teñen algunha, e son 44 notas en total.
FORMAS = (
    ("medra", re.compile(
        r"Entre el Censo de (\d{4}) y el anterior, crece el término del "
        r"municipio porque incorpora a ([^|]+)")),
    ("mingua", re.compile(
        r"Entre el Censo de (\d{4}) y el anterior, disminuye el término del "
        r"municipio porque (?:independiza|se segrega) ([^|]+)")),
    ("nace", re.compile(
        r"Entre el Censo de (\d{4}) y el anterior, aparece este municipio "
        r"porque se segrega del municipio ([^|]+)")),
    ("nace_fusion", re.compile(
        r"Entre el Censo de (\d{4}) y el anterior, aparece este municipio "
        r"porque se fusionan los municipios ([^|]+)")),
    ("renomea", re.compile(
        r"Entre el Censo de (\d{4}) y el anterior, aparece este municipio "
        r"porque cambia de nombre y desaparece el municipio ([^|]+)")),
    ("desaparece", re.compile(
        r"Entre el Censo de (\d{4}) y el anterior, este municipio desaparece "
        r"porque se integra en el municipio ([^|]+)")),
)


def alteracions(texto: str) -> list[dict]:
    """As notas de alteración do pé da páxina do INE, en orde de ano."""
    fóra = []
    for tipo, rex in FORMAS:
        for m in rex.finditer(texto):
            fóra.append({"ano": int(m.group(1)), "tipo": tipo,
                         "quen": m.group(2).strip().rstrip(".")})
    return sorted(fóra, key=lambda x: x["ano"])


def ingerir_censos(raiz: Path, rexistro: RexistroFontes | None = None) -> dict:
    rexistro = rexistro or RexistroFontes.cargar()
    fonte = rexistro[FONTE_ID]
    fonte_utilizable(fonte)

    codigos = _codigos(raiz)
    instante = dt.datetime.now(dt.timezone.utc)
    destino = raiz / "data" / "bronze" / fonte.id / instante.strftime("%Y-%m-%dT%H%M%SZ")
    destino.mkdir(parents=True, exist_ok=True)

    series: dict[str, dict] = {}
    propias: dict[str, dict] = {}
    fallos: list[str] = []

    with httpx.Client(timeout=60.0, headers={"User-Agent": UA}) as c:
        for i, ine in enumerate(codigos):
            prov, mun = ine[:2], ine[2:]
            r = c.get(
                "https://www.ine.es/intercensal/intercensal.do",
                params={"search": "3", "codigoProvincia": prov, "codigoMunicipio": mun},
            )
            if r.status_code != 200:
                fallos.append(ine)
                continue
            (destino / f"{ine}.html").write_bytes(r.content)
            html = r.content.decode("utf-8", errors="replace")
            fusionado = ine in set(ALIAS_INE.values())
            doc = parsear(html, ine, minimo_anos=1 if fusionado else 10)
            if doc is None:
                # Os fusionados non teñen serie longa propia e non son un
                # fallo: o seu pasado compóñense despois coas series dos
                # concellos que os formaron.
                if not fusionado:
                    fallos.append(ine)
            elif fusionado:
                propias[ine] = doc          # o seu 2021, que ninguén máis ten
            else:
                series[ine] = doc
            if i % 50 == 0:
                print(f"    {i}/{len(codigos)}…", flush=True)
            time.sleep(PAUSA_S)

    _compoñer(series, propias)

    if len(fallos) > 3:
        raise RuntimeError(
            f"Censos INE: {len(fallos)} concellos sen táboa ({fallos[:10]}…). "
            "Cambiou a aplicación do INE: revisar o parser."
        )

    web = raiz / "apps" / "web" / "public" / "datos"
    web.mkdir(parents=True, exist_ok=True)
    (web / "censos.json").write_text(
        json.dumps({
            "actualizado": instante.date().isoformat(),
            "fonte": "INE. Alteraciones de los municipios en los Censos de Población desde 1842",
            "url": "https://www.ine.es/intercensal/",
            "atribucion": "Fuente: Sitio web del INE: www.ine.es",
            "nota": "Serie canónica: poboación de dereito; onde falta úsase a de feito. "
                    "Os fogares miden conceptos parecidos pero non idénticos en cada censo.",
            "series": dict(sorted(series.items())),
        }, ensure_ascii=False),
        encoding="utf-8",
    )

    manifesto = {
        "fonte": fonte.id,
        "ingerido_o": instante.isoformat(timespec="seconds"),
        "concellos": len(series),
        "fallos": fallos,
        "sha256_exemplo": hashlib.sha256(
            (destino / f"{codigos[0]}.html").read_bytes()
        ).hexdigest(),
    }
    (destino / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return manifesto
