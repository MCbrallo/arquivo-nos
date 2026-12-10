"""
APOI: o arquivo oral do Museo do Pobo Galego, por concello.

Era o outro oco insubstituíble. Todo o que ten a plataforma vén de
documentos, e a tradición oral é precisamente o que nunca chegou a
documento: podíase dicir cantas disposicións do XIX mencionan un concello, e
non que se cantaba nel.

**A vía, e por que esta.** O repositorio ten OAI-PMH e funciona, pero vive en
`/cgi/`, que o seu `robots.txt` veta. Non se usa. Non se usa tampouco a
adiviñanza: `/id/repository` devolve un volcado RDF cos **2.163
identificadores** nunha soa petición, e está fóra do que o robots prohibe.
Desde aí percórrense as fichas unha a unha, cun segundo entre elas.

**Por que hai que percorrelas.** O RDF de cada ficha só trae os nomes dos
ficheiros e o título: o administrador non configurou o mapeo completo, e o
concello —que é o que fai falla— só está no HTML.

**O informante si se nomea, e a diferenza con Nomes e Voces é deliberada.**
Alí non se publican nomes porque son persoas asasinadas. Aquí o informante é
quen transmitiu a peza: nomealo é atribución, non exposición, e é como o
propio arquivo o presenta. Quen cantou «A Belén camina» en Forcarei en 1983
chamábase Dolores Portos, e iso forma parte do dato.

Licenza: **CC BY-NC**, admisible por ser este un proxecto sen uso comercial
(`meta.uso_comercial: false`). Non se descarga ningún audio: metadatos e
ligazón á ficha, que queda na casa que a custodia.
"""

from __future__ import annotations

import datetime as dt
import json
import re
import time
from collections import Counter
from pathlib import Path

import httpx

from .alias import ALIAS_CONCELLO, normalizar
from .fontes import RexistroFontes, fonte_utilizable

FONTE_ID = "apoi-museo-do-pobo"
UA = ("ArquivoNos/0.1 (proxecto de memoria territorial de Galicia; "
      "contacto: https://arquivonos.com)")
VOLCADO = "https://apoi.museodopobo.gal/id/repository"
FICHA = "https://apoi.museodopobo.gal/id/eprint/{n}"
POR_CONCELLO = 8


def _campos(html: str) -> dict[str, str]:
    """Le a táboa de metadatos da ficha (<th>etiqueta</th><td>valor</td>)."""
    saida = {}
    for k, v in re.findall(r"<th[^>]*>\s*([^<]{2,60}?)\s*:?\s*</th>\s*<td[^>]*>(.*?)</td>",
                           html, re.S):
        limpo = re.sub(r"<[^>]+>", " ", v)
        limpo = re.sub(r"&gt;", ">", limpo)
        limpo = re.sub(r"&amp;", "&", limpo)
        saida[k.strip()] = " ".join(limpo.split())
    return saida


def _titulo(html: str) -> str | None:
    m = re.search(r"<title>(.*?)</title>", html, re.S)
    if not m:
        return None
    t = re.sub(r"\s*-\s*APOI.*$", "", m.group(1))
    # O <title> remata en «Título  -» cando o subtítulo está baleiro.
    t = re.sub(r"[\s-]+$", "", t).strip()
    return t or None


def ingerir_oral(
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

    concellos = {
        normalizar(e["n"]): e["ine"]
        for e in json.loads((web / "indice.json").read_text(encoding="utf-8"))
        if e["tipo"] == "concello"
    }
    for alias, ine in ALIAS_CONCELLO.items():
        concellos.setdefault(alias, ine)

    # Estado, para poder retomar: 2.163 fichas a un segundo son 36 minutos.
    ruta_saida = web / "oral.json"
    pezas: dict[str, dict] = {}
    if continuar and ruta_saida.exists():
        pezas = json.loads(ruta_saida.read_text(encoding="utf-8")).get("_pezas", {})
        if pezas:
            print(f"    (retomando: xa había {len(pezas)} fichas)", flush=True)

    with httpx.Client(timeout=90.0, follow_redirects=True,
                      headers={"User-Agent": UA, "Accept": "text/html"}) as c:
        rdf = c.get(VOLCADO, headers={"Accept": "application/rdf+xml"})
        rdf.raise_for_status()
        (destino / "repository.rdf").write_bytes(rdf.content)
        ids = sorted({int(x) for x in re.findall(r"/id/eprint/(\d+)", rdf.text)})
        if limite:
            ids = ids[:limite]
        print(f"    {len(ids)} fichas no volcado", flush=True)

        for i, n in enumerate(ids, 1):
            if str(n) in pezas:
                continue
            try:
                r = c.get(FICHA.format(n=n))
            except httpx.HTTPError:
                continue
            if r.status_code != 200:
                continue
            campos = _campos(r.text)
            lugar = campos.get("Lugar de compilación") or ""
            # «Forcarei - Soutelo de Montes - Magdalena, A»: o concello é o
            # primeiro tramo. Os seguintes son parroquia e lugar.
            concello = lugar.split(" - ")[0].strip() if lugar else ""
            pezas[str(n)] = {
                "t": _titulo(r.text),
                "concello": concello or None,
                "lugar": lugar or None,
                "tipo": campos.get("Tipo de rexistro"),
                "feito": campos.get("Feito rexistrado"),
                "areas": campos.get("Áreas de coñecemento"),
                "col": campos.get("Colección"),
                "inf": campos.get("Informante"),
                "comp": campos.get("Compilador"),
                "data": campos.get("Data"),
                "dur": campos.get("Duración do corte"),
            }
            if i % 100 == 0:
                _gardar(ruta_saida, instante, pezas, concellos)
                print(f"    {i}/{len(ids)} fichas", flush=True)
            time.sleep(1.0)          # sen Crawl-delay declarado: un segundo

    manifesto = _gardar(ruta_saida, instante, pezas, concellos)
    manifesto["fonte"] = FONTE_ID
    manifesto["ingerido_o"] = instante.isoformat(timespec="seconds")
    (destino / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return manifesto


def _gardar(ruta: Path, instante: dt.datetime, pezas: dict, concellos: dict) -> dict:
    por_concello: dict[str, dict] = {}
    sen_casar: Counter = Counter()
    for pid, p in pezas.items():
        nome = p.get("concello")
        if not nome:
            continue
        ine = concellos.get(normalizar(nome))
        if not ine:
            sen_casar[nome] += 1
            continue
        caixa = por_concello.setdefault(ine, {"n": 0, "pezas": [], "coleccions": {}})
        caixa["n"] += 1
        col = p.get("col")
        if col:
            caixa["coleccions"][col] = caixa["coleccions"].get(col, 0) + 1
        if len(caixa["pezas"]) < POR_CONCELLO and p.get("t"):
            caixa["pezas"].append({
                "id": pid, "t": p["t"], "tipo": p.get("tipo"),
                "inf": p.get("inf"), "data": p.get("data"),
                "lugar": p.get("lugar"), "dur": p.get("dur"),
            })
    for v in por_concello.values():
        v["coleccions"] = sorted(v["coleccions"].items(), key=lambda x: -x[1])[:3]

    # ESCRITURA ATÓMICA. Esta orde garda cada 100 fichas e tarda media hora;
    # se alguén le o ficheiro no medio (scripts/cobertura.py, por exemplo)
    # collería un JSON cortado pola metade. Escríbese ao lado e renoméase,
    # que no mesmo sistema de ficheiros é atómico: ou está o vello ou está o
    # novo, nunca a metade dun.
    temporal = ruta.with_suffix(".json.parcial")
    temporal.write_text(json.dumps({
        "actualizado": instante.date().isoformat(),
        "fonte": "APOI — Arquivo do Patrimonio Oral da Identidade, Museo do Pobo Galego",
        "atribucion": "APOI · Museo do Pobo Galego",
        "url_fonte": "https://apoi.museodopobo.gal/",
        "licenza": "CC BY-NC — admisible por ser este un proxecto sen uso comercial",
        "clase_evidencia": "memoria_oral",
        "nota": "Gravacións de campo con informante, lugar e data. Non se "
                "descarga ningún audio: a peza queda no arquivo que a custodia "
                "e desde aquí lígase a ela.",
        "nota_informantes": "Os informantes van co seu nome porque é atribución: "
                            "son quen transmitiu a peza, e así o presenta o "
                            "propio arquivo.",
        "total_fichas": len(pezas),
        # Dez gravacións non son de ningún concello: fixéronse en Montevideo,
        # Nova York, Barcelona e nos Ancares de León. Non son un fallo de
        # casamento, son a emigración, e tirar con elas sería perder o dato
        # máis elocuente do arquivo.
        "fora_de_galicia": sorted(
            ((n, c) for n, c in sen_casar.items()), key=lambda x: -x[1]
        ),
        "por_concello": dict(sorted(por_concello.items())),
        "_pezas": pezas,
    }, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    temporal.replace(ruta)

    return {
        "fichas": len(pezas),
        "concellos": len(por_concello),
        "asignadas": sum(v["n"] for v in por_concello.values()),
        "sen_casar": sen_casar.most_common(10),
    }
