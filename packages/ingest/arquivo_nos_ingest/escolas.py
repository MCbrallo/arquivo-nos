"""
As Escolas da Emigración, do Consello da Cultura Galega.

## Que son

Entre finais do XIX e 1936, as sociedades de instrución que os emigrantes
galegos fundaron na Habana, en Bos Aires e en Montevideo levantaron escolas
**nas súas propias aldeas**. Mandaban os cartos desde América para que os
nenos da parroquia da que eles saíran aprendesen a ler.

O Consello da Cultura Galega catalogounas: onde están, de que ano son, quen
as pagou e como están hoxe. É, para un atlas que fala de emigración, a mellor
historia que ten este país: unha liña que sae dunha aldea, cruza o Atlántico
e volve convertida nun edificio que aínda está en pé.

## A licenza

O catálogo non declara licenza e non hai permiso expreso. Publícase citando
sempre o Consello da Cultura Galega e ligando á súa ficha, nun sitio **sen
fins comerciais**, e retírase se o Consello o pide. Está gravado na fonte
`ccg-escolas-emigracion` e cúmprese en tres sitios: a cadea de atribución en
cada escola, a folla «Quen fai isto», e a porta que non deixa servir nada
sen elas.

Se algún día este sitio tivese ingresos, esta fonte sae antes.

## Como se colle, e por que así

**Unha soa petición para o groso.** `openlayers_kml.php` devolve un KML cos
301 puntos, co seu identificador e a súa coordenada, nunha chamada. Non hai
que rastrexar un índice.

**E despois unha ficha por escola, cada dez segundos.** É o `Crawl-delay`
que declara o robots.txt do dominio principal. O subdominio dos mapas non
ten robots propio, e a ausencia dun robots non é permiso para ir máis
rápido: aplícase o do sitio.

Trescentas unha fichas a dez segundos son cincuenta minutos. Págase.

**A codificación é ISO-8859-1**, aínda que a páxina non o declare ben. Sen
iso, «A Coruña» chega como «A Coru\\ufffda» e o casamento por nome falla.
"""

from __future__ import annotations

import datetime as dt
import json
import re
import time
import unicodedata
from pathlib import Path

import httpx

from .fontes import RexistroFontes, fonte_utilizable

FONTE_ID = "ccg-escolas-emigracion"
BASE = "http://mapas.consellodacultura.gal/escolas"
# Sen til: unha cabeceira HTTP vai en ASCII e «ánimo» rompe a petición
# antes de saír. Dise igual, e enténdese igual.
UA = ("ArquivoNos/0.1 (atlas de memoria territorial de Galicia, "
      "non commercial; contacto: https://arquivonos.com)")
AGARDA = 10.0   # o Crawl-delay que declara o sitio

# Os campos que a ficha publica como pares «etiqueta: valor».
CAMPOS = {
    "Nome actual": "nome_actual",
    "Lugar": "lugar",
    "Parroquia": "parroquia",
    "Concello": "concello",
    "Comarca": "comarca",
    "Provincia": "provincia",
    "Inauguración": "ano",
}


def _texto(html: str) -> list[str]:
    t = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>", " ", html)
    t = re.sub(r"<[^>]+>", "\n", t)
    import html as h
    return [x.strip() for x in h.unescape(t).split("\n") if x.strip()]


# Quen a pagou. A ficha lista os promotores co seu nome e co que puxeron
# («Compra do terreo», «Construción de nova feitura», «Doazóns diversas»).
#
# A cabeceira do bloque é «Promotor» ou «Promotores» segundo cantos haxa, así
# que non se busca por ela: búscase a chamada, que é sempre a mesma. Buscando
# a cabeceira en plural saían 55 fichas de 303; buscando a chamada, 294.
PROMOTOR = re.compile(
    r"ver_info_promotor\((\d+)[^>]*>\s*(?:<img[^>]*/?>)?\s*"
    r"<span[^>]*>(.*?)</span>\s*</div>\s*(?:<ul>(.*?)</ul>)?", re.S)

# E de onde mandaban os cartos. Está no propio nome da sociedade: «Hijos del
# Ayuntamiento de La Estrada **en La Habana**». Non se adiviña nin se deduce
# de nada: ou o nome o di, ou non se di.
CIDADES = (
    ("A Habana", ("la habana", "habana")),
    ("Bos Aires", ("buenos aires", "bos aires")),
    ("Montevideo", ("montevideo",)),
    ("Nova York", ("nueva york", "new york", "nova york")),
    ("Río de Xaneiro", ("rio de janeiro",)),
    ("Santos", ("santos",)),
    ("Caracas", ("caracas",)),
    ("México", ("mexico",)),
)


def _promotores(bruto: str) -> list[dict]:
    import html as h
    fóra = []
    for _id, nome, ul in PROMOTOR.findall(bruto):
        n = h.unescape(re.sub(r"<[^>]+>", "", nome)).strip()
        if not n:
            continue
        puxo = [h.unescape(re.sub(r"<[^>]+>", "", x)).strip()
                for x in re.findall(r"<li[^>]*>(.*?)</li>", ul or "", re.S)]
        # Comparación por subcadea e non por expresión regular. A primeira
        # versión usaba `` e o ficheiro acabou cun carácter de retroceso
        # de verdade dentro do patrón: as oito cidades daban falso e ninguén
        # o vería, porque un promotor sen cidade non parece un erro.
        chan = unicodedata.normalize("NFD", n.lower())
        chan = "".join(c for c in chan if unicodedata.category(c) != "Mn")
        cidade = next((c for c, formas in CIDADES
                       if any(f in chan for f in formas)), None)
        fóra.append({"id": int(_id), "n": n,
                     "puxo": [x for x in puxo if x][:6],
                     "cidade": cidade})
    # A mesma ficha repite o promotor no mosaico lateral: quítanse os dobres.
    vistos, limpo = set(), []
    for x in fóra:
        if x["id"] in vistos:
            continue
        vistos.add(x["id"])
        limpo.append(x)
    return limpo


def _ficha(html: str) -> dict:
    liñas = _texto(html)
    d: dict[str, str] = {}
    for i, l in enumerate(liñas):
        chave = CAMPOS.get(l.rstrip(":"))
        if chave and i + 1 < len(liñas):
            d[chave] = liñas[i + 1]
    # Os dous usos e a descrición veñen como bloque, non como par.
    for etiqueta, chave in (("Uso no pasado", "uso_antes"),
                            ("Uso na actualidade", "uso_hoxe")):
        if etiqueta in liñas:
            i = liñas.index(etiqueta)
            if i + 1 < len(liñas):
                d[chave] = liñas[i + 1]
    if "Descrición e historia" in liñas:
        i = liñas.index("Descrición e historia")
        # Ata a seguinte cabeceira coñecida ou o final.
        corte = len(liñas)
        for fin in ("Bibliografía", "Fontes", "Imaxes", "Planos"):
            if fin in liñas[i:]:
                corte = min(corte, i + liñas[i:].index(fin))
        d["historia"] = " ".join(liñas[i + 1:corte])[:4000]
    return d


def refacer_do_bronce(raiz: Path) -> dict:
    """Volve analizar as fichas gardadas, sen baixar nada.

    Para isto existe o bronce. Cando o analizador mellora (aquí: aprendeu a
    ler os promotores, que estaban na páxina desde o primeiro día), non hai
    por que volver molestar ao servidor nin agardar outra hora: léese o que
    xa está.
    """
    import json as _json
    base = raiz / "data" / "bronze" / "ccg-escolas"
    lotes = sorted(p for p in base.glob("*") if p.is_dir())
    if not lotes:
        raise FileNotFoundError("non hai colleita no bronce")
    lote = lotes[-1]
    silver = raiz / "data" / "silver" / "escolas.json"
    doc = _json.loads(silver.read_text(encoding="utf-8"))
    n_con = 0
    for e in doc["escolas"]:
        f = lote / f"escola-{e['id']}.html"
        if not f.exists():
            continue
        bruto = f.read_text(encoding="utf-8")
        ps = _promotores(bruto)
        if ps:
            e["promotores"] = ps
            n_con += 1
    silver.write_text(_json.dumps(doc, ensure_ascii=False), encoding="utf-8")
    con_cidade = sum(1 for e in doc["escolas"]
                     for p in (e.get("promotores") or []) if p.get("cidade"))
    return {"escolas": len(doc["escolas"]), "con_promotor": n_con,
            "promotores_con_cidade": con_cidade, "lote": lote.name}


def _pedir(c: httpx.Client, url: str, tentativas: int = 3) -> httpx.Response:
    """O servidor corta a conexión de cando en vez, e non é culpa nosa.

    É un Apache vello: pecha a conexión no medio dunha resposta de trescentos
    quilobytes sen dicir nada («peer closed connection without sending
    complete message body»). Con curl non pasaba porque non reusa a conexión.
    Reintentase, e entre intento e intento agárdase o mesmo que entre
    peticións: se o servidor está a ter un mal momento, insistir máis rápido
    é a peor idea posible.
    """
    ultimo: Exception | None = None
    for n in range(tentativas):
        try:
            # `identity` e non gzip. O servidor anuncia trescentos mil
            # bytes e corta a resposta comprimida nos quince mil: pediulle
            # a curl sen compresión e chegou enteira, e a httpx tamén en
            # canto se lle quita o gzip de serie. Non é a rede: é o Apache.
            r = c.get(url, headers={"Connection": "close",
                                    "Accept-Encoding": "identity"})
            r.raise_for_status()
            return r
        except Exception as e:                           # noqa: BLE001
            ultimo = e
            if n + 1 < tentativas:
                time.sleep(AGARDA)
    raise ultimo                                          # type: ignore[misc]


def ingerir_escolas(raiz: Path, rexistro: RexistroFontes | None = None,
                    limite: int | None = None) -> dict:
    rexistro = rexistro or RexistroFontes.cargar()
    fonte = rexistro[FONTE_ID]
    fonte_utilizable(fonte)

    instante = dt.datetime.now(dt.timezone.utc)
    destino = (raiz / "data" / "bronze" / "ccg-escolas"
               / instante.strftime("%Y-%m-%dT%H%M%SZ"))
    destino.mkdir(parents=True, exist_ok=True)

    with httpx.Client(timeout=90.0, headers={"User-Agent": UA},
                      follow_redirects=True) as c:
        # ── 1. o KML: os 301 puntos nunha soa petición ───────────────────
        r = _pedir(c, f"{BASE}/openlayers_kml.php")
        kml = r.content.decode("utf-8", "replace")
        (destino / "puntos.kml").write_text(kml, encoding="utf-8")

        puntos = []
        for p in re.findall(r"<Placemark>[\s\S]*?</Placemark>", kml):
            m = re.search(r"ver_info_parcela\((\d+)\)", p)
            n = re.search(r">([^<]+)</b>", p)
            co = re.search(r"<coordinates>([-\d.]+),([-\d.]+)", p)
            if not (m and n and co):
                continue
            puntos.append({"id": int(m.group(1)), "n": n.group(1).strip(),
                           "lon": float(co.group(1)),
                           "lat": float(co.group(2))})
        print(f"  {len(puntos)} escolas no mapa do Consello")

        # ── 2. unha ficha por escola, cada dez segundos ──────────────────
        escolas = []
        fallos = []
        for i, pt in enumerate(puntos[:limite]):
            time.sleep(AGARDA)
            u = f"{BASE}/datos_escola.php?cod_escls={pt['id']}"
            try:
                rr = _pedir(c, u)
            except Exception as e:                       # noqa: BLE001
                fallos.append({"id": pt["id"], "erro": str(e)[:120]})
                continue
            html = rr.content.decode("iso-8859-1", "replace")
            (destino / f"escola-{pt['id']}.html").write_text(html,
                                                            encoding="utf-8")
            d = _ficha(html)
            ps = _promotores(html)
            if ps:
                d["promotores"] = ps
            d.update({"id": pt["id"], "n": pt["n"],
                      "lon": pt["lon"], "lat": pt["lat"], "url": u})
            escolas.append(d)
            if (i + 1) % 25 == 0:
                print(f"    {i + 1} de {len(puntos)}")

    doc = {
        "actualizado": instante.date().isoformat(),
        "fonte": "As Escolas da Emigración, Arquivo da Emigración Galega",
        "autoridade": "Consello da Cultura Galega",
        "url": f"{BASE}/",
        "licenza": "sen licenza declarada: úsase citando a fonte e ligando "
                   "á ficha do Consello da Cultura Galega",
        "nota": "Escolas levantadas en Galicia coas achegas das sociedades de "
                "instrución fundadas por emigrantes galegos na Habana, en Bos "
                "Aires e en Montevideo. Cada unha liga á súa ficha no "
                "Consello da Cultura Galega.",
        "escolas": escolas,
        "fallos": fallos,
    }
    saida = raiz / "data" / "silver" / "escolas.json"
    saida.parent.mkdir(parents=True, exist_ok=True)
    saida.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")

    con_ano = sum(1 for e in escolas if e.get("ano"))
    return {"escolas": len(escolas), "con_ano": con_ano,
            "fallos": len(fallos), "bronce": str(destino)}
