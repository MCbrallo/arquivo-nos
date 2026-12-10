"""
DOG: o Diario Oficial de Galicia, que si ten canle estruturada.

Antes dicíase «non se localizou unha canle estruturada do DOG» e era certo
mentres se buscou onde non estaba. O buscador oficial carga os resultados por
JavaScript e devolve cero por POST; o RSS só trae o día de hoxe; e o índice
diario (`Indice142_gl.pdf`) é PDF, que o `robots.txt` da Xunta veta
expresamente (`Disallow: /dog/*.pdf`).

**A porta está no sumario por seccións.** A portada liga a
`mostrarContenido.do?…&ruta=/AAAA/AAAAMMDD/SeccionesN_gl.html`, que é HTML,
non está vetado, e lista TODOS os documentos do día como
`/dog/Publicados/AAAA/AAAAMMDD/Anuncio*_gl.html`. Cada sumario leva ademais
ligazón ao día anterior, así que o arquivo percórrese cara atrás sen adiviñar
datas. Chega ata 2013; antes diso o formato é outro.

**Só se collen os `.html`.** De cada documento hai versión HTML e PDF, e o PDF
está vetado. Non se toca.

**Que se garda e por que non todo.** O sumario dá título, rango, sección e
ligazón: iso xa é o que fai falla para dicir «neste concello publicáronse 47
disposicións oficiais». Baixar os 100.000 documentos enteiros sería outra
orde de magnitude para engadir moi pouco. Se algún día fai falla o texto —as
zonas de produción das denominacións de orixe, por exemplo— pídense **só eses**,
que se identifican polo título.

Licenza: reutilización da información do sector público (Lei 37/2007), que é a
mesma base coa que xa entra a Gazeta.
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

FONTE_ID = "dog"
UA = ("ArquivoNos/0.1 (proxecto de memoria territorial de Galicia; "
      "contacto: https://arquivonos.com)")
SUMARIO = "https://www.xunta.gal/diario-oficial-galicia/mostrarContenido.do"
PARAMS = {"paginaCompleta": "false", "idEstado": "5", "rutaRelativa": "true"}
SECCIONS = (1, 2, 3)

# «/dog/Publicados/2026/20260730/AnuncioG0760-240726-0004_gl.html»
DOC = re.compile(r'href="(/dog/Publicados/(\d{4})/(\d{8})/([^"/]+)_gl\.html)"')
# O título vai no texto da ligazón, que ás veces leva etiquetas dentro.
FILA = re.compile(
    r'href="/dog/Publicados/\d{4}/\d{8}/[^"]+_gl\.html"[^>]*>(.*?)</a>', re.S
)


def _limpar(t: str) -> str:
    t = re.sub(r"<[^>]+>", " ", t)
    t = t.replace("&nbsp;", " ").replace("&amp;", "&").replace("&oacute;", "ó")
    return " ".join(t.split())


def _dia(c: httpx.Client, data: str) -> list[dict]:
    """Todos os documentos publicados nun día, das tres seccións."""
    ano = data[:4]
    saida: dict[str, dict] = {}
    for sec in SECCIONS:
        r = c.get(SUMARIO, params={**PARAMS,
                                   "ruta": f"/{ano}/{data}/Secciones{sec}_gl.html"})
        # OLLO: devolve 200 cunha páxina de erro. Fiarse do código de estado
        # daría por bo un día baleiro. É a mesma trampa que Galiciana.
        if r.status_code != 200 or "non existe" in r.text or "non atopada" in r.text:
            continue
        titulos = [_limpar(x) for x in FILA.findall(r.text)]
        for i, m in enumerate(DOC.finditer(r.text)):
            ruta, _, _, ident = m.groups()
            if ident in saida:
                continue
            saida[ident] = {
                "id": ident,
                "t": titulos[i][:300] if i < len(titulos) else None,
                "sec": sec,
                "url": "https://www.xunta.gal" + ruta,
            }
        time.sleep(0.4)
    return list(saida.values())


def ingerir_dog(
    raiz: Path,
    rexistro: RexistroFontes | None = None,
    dende: str = "2013-01-01",
    limite_dias: int | None = None,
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
    # Buscar por palabra enteira: sen isto, «Cea» casa dentro de «Oceanía» e
    # «Mos» dentro de «Mosteiro».
    patrons = {
        nome: re.compile(r"(?<![\wáéíóúñ])" + re.escape(nome) + r"(?![\wáéíóúñ])",
                         re.I)
        for nome in concellos
    }

    # O DOG enteiro son 29 MB e ningunha páxina o pide: a interface le o
    # resumo e o detalle por concello. Vive fóra do que se serve (ver
    # scripts/rutas.py).
    ruta = raiz / "data" / "silver" / "dog.json"
    ruta.parent.mkdir(parents=True, exist_ok=True)
    dias: dict[str, list] = {}
    if continuar and ruta.exists():
        dias = json.loads(ruta.read_text(encoding="utf-8")).get("_dias", {})
        if dias:
            print(f"    (retomando: xa había {len(dias)} días)", flush=True)

    hoxe = dt.date.today()
    inicio = dt.date.fromisoformat(dende)
    pendentes = [
        d.isoformat().replace("-", "")
        for i in range((hoxe - inicio).days + 1)
        if (d := hoxe - dt.timedelta(days=i)).weekday() < 5   # o DOG non sae en finde
    ]
    pendentes = [x for x in pendentes if x not in dias]
    if limite_dias:
        pendentes = pendentes[:limite_dias]

    with httpx.Client(timeout=90.0, follow_redirects=True,
                      headers={"User-Agent": UA}) as c:
        for i, data in enumerate(pendentes, 1):
            try:
                dias[data] = _dia(c, data)
            except httpx.HTTPError:
                continue
            if i % 25 == 0 or i == len(pendentes):
                _gardar(ruta, instante, dias, concellos, patrons)
                docs = sum(len(v) for v in dias.values())
                print(f"    {i}/{len(pendentes)} días · {docs:,} documentos",
                      flush=True)

    manifesto = _gardar(ruta, instante, dias, concellos, patrons)
    manifesto["fonte"] = FONTE_ID
    manifesto["ingerido_o"] = instante.isoformat(timespec="seconds")
    (destino / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return manifesto


# Os organismos da administración que levan nome de lugar. Non é unha lista
# de todos os que existen: son os que aparecen no DOG un día si e outro
# tamén, e abondan para medir canto pesa o efecto.
ORGANISMO = re.compile(
    r"(área sanitaria|departamento territorial|xefatura territorial|"
    r"delegación territorial|xerencia|autoridade portuaria|universidade|"
    r"consorcio|mancomunidade|distrito|partido xudicial)"
    r"[^,.;]{0,45}\bde\s", re.I)


def _gardar(ruta: Path, instante: dt.datetime, dias: dict,
            concellos: dict, patrons: dict) -> dict:
    por_concello: dict[str, dict] = {}
    denominacions: list[dict] = []
    for data, docs in dias.items():
        for d in docs:
            t = d.get("t") or ""
            # As denominacións de orixe: o único dominio sen fonte.
            # Márcanse aquí para poder pedir despois só eses textos.
            if re.search(r"denominaci[óo]n de (orixe|origen)|indicaci[óo]n xeogr", t, re.I):
                denominacions.append({**d, "data": data})
            for nome, pat in patrons.items():
                if pat.search(t):
                    ine = concellos[nome]
                    caixa = por_concello.setdefault(
                        ine, {"n": 0, "n_organismo": 0, "docs": [], "anos": {}})
                    caixa["n"] += 1
                    # O reparto por ano cóntase aquí e non despois: `docs`
                    # queda topado en seis, así que quen queira debuxar unha
                    # serie a partir del estará a debuxar os seis últimos e
                    # chamándolle historia.
                    ano = str(data)[:4]
                    caixa["anos"][ano] = caixa["anos"].get(ano, 0) + 1
                    # Moitas mencións non son do lugar senón dun organismo
                    # que leva o seu nome: «Área Sanitaria de Vigo»,
                    # «Departamento Territorial de Pontevedra». En Vigo son
                    # 1.265 de 1.917. Non se descartan (unha resolución da
                    # Área Sanitaria de Vigo adoita ser de Vigo), pero
                    # cóntanse aparte para poder dicilo, porque unha cifra
                    # que se le como outra cousa é unha cifra mal dada.
                    if ORGANISMO.search(t) and not re.search(
                            r"concello de\s+" + re.escape(nome), t, re.I):
                        caixa["n_organismo"] = caixa.get("n_organismo", 0) + 1
                    if len(caixa["docs"]) < 6:
                        caixa["docs"].append({"t": t[:160], "data": data,
                                              "url": d["url"]})

    temporal = ruta.with_suffix(".json.parcial")
    temporal.write_text(json.dumps({
        "actualizado": instante.date().isoformat(),
        "fonte": "Diario Oficial de Galicia",
        "atribucion": "Xunta de Galicia · DOG",
        "url_fonte": "https://www.xunta.gal/diario-oficial-galicia",
        "licenza": "reutilización de información do sector público (Lei 37/2007)",
        "clase_evidencia": "evidencia_documental",
        "nota": "Disposicións e anuncios oficiais que nomean o concello no "
                "título. Mide actividade administrativa, non importancia: un "
                "concello con moitas expropiacións sae alto.",
        "dias_colleitados": len(dias),
        # O rango REAL colleitado, para que a ficha poida dicir «do X ao Y»
        # mentres a colleita avanza cara atrás, en vez de finxir que é todo.
        "dende": min(dias) if dias else None,
        "ata": max(dias) if dias else None,
        "documentos": sum(len(v) for v in dias.values()),
        "denominacions_de_orixe": denominacions[:200],
        "por_concello": dict(sorted(por_concello.items())),
        "_dias": dias,
    }, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    temporal.replace(ruta)

    return {
        "dias": len(dias),
        "documentos": sum(len(v) for v in dias.values()),
        "concellos": len(por_concello),
        "denominacions_atopadas": len(denominacions),
    }
