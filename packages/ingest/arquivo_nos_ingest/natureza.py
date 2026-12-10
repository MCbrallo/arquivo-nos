"""
Que vive aquí — biodiversidade observada por concello (GBIF).

GBIF ten 2.728.431 observacións en Galicia. **Non se descargan.** Serían
centos de megas de rexistros individuais para contestar unha pregunta que é
agregada: que se ten visto neste concello.

O truco está en que GBIF acepta un polígono como filtro. Así que se lle
pregunta 313 veces, unha por concello, cun `limit=0` (non queremos os
rexistros, queremos o reconto) e unhas cantas facetas. Dúas peticións por
concello en vez de 2,7 millóns de filas.

**A agrupación GADM non serve aquí.** GBIF ten Galicia como `ESP.12_1` e as
provincias como nivel 2, pero o nivel 3 en Galicia son comarcas sen nome
(`n.a. (145)`). Por iso se vai polo polígono real do concello.

**Que se publica e que non.** Publícanse recontos e nomes de especie a
escala de concello, que é a mesma resolución á que traballan os atlas de
distribución publicados. Non se publica ningunha coordenada de observación:
§25 vale tamén para unha orquídea rara ou un niño. GBIF xa escurece por si
mesmo os rexistros sensibles, e este conector non desfai ese traballo.

Licenza: cada rexistro de GBIF ten a súa (CC0, CC BY ou CC BY-NC). Aquí non
se redistribúe ningún rexistro: publícanse feitos agregados derivados deles,
citando a GBIF como obriga a súa política de uso.
"""

from __future__ import annotations

import datetime as dt
import json
import time
from pathlib import Path

import httpx
from shapely.geometry import shape
from shapely.geometry.polygon import orient

from .fontes import RexistroFontes, fonte_utilizable

FONTE_ID = "gbif"
UA = ("ArquivoNos/0.1 (proxecto de memoria territorial de Galicia; "
      "contacto: https://arquivonos.com)")
BUSCA = "https://api.gbif.org/v1/occurrence/search"
ESPECIE = "https://api.gbif.org/v1/species/{clave}"
VERNACULOS = "https://api.gbif.org/v1/species/{clave}/vernacularNames"

# Clases que se contan aparte: son as que unha persoa recoñece como grupos.
GRUPOS = {
    "Aves": "aves",
    "Mammalia": "mamíferos",
    "Amphibia": "anfibios",
    "Reptilia": "réptiles",
    "Actinopterygii": "peixes",
    "Insecta": "insectos",
    "Magnoliopsida": "plantas con flor",
    "Liliopsida": "monocotiledóneas",
    "Polypodiopsida": "fentos",
    "Agaricomycetes": "cogomelos",
}


def _wkt_do_concello(f: dict) -> str | None:
    """Polígono simplificado e ben orientado, que é o que GBIF admite.

    Un concello con illas ou con enclaves daría un MultiPolygon; GBIF quere
    un anel só, así que se usa a peza máis grande. O que se perde son
    illotes, e dise no manifesto en vez de disimularse.
    """
    xeo = shape(f["geometry"])
    if xeo.geom_type == "MultiPolygon":
        xeo = max(xeo.geoms, key=lambda g: g.area)
    for tol in (0.002, 0.004, 0.008):
        simple = orient(xeo.simplify(tol), sign=1.0)
        if simple.is_empty or not simple.is_valid:
            continue
        wkt = simple.exterior.envelope.wkt if len(simple.exterior.coords) > 500 else simple.wkt
        if len(wkt) < 8000:
            return wkt
    return None


def _nome_da_especie(c: httpx.Client, clave: str, memoria: dict) -> dict:
    if clave in memoria:
        return memoria[clave]
    ficha = {"cientifico": None, "vulgar": None, "clase": None}
    try:
        d = c.get(ESPECIE.format(clave=clave)).json()
        ficha["cientifico"] = d.get("canonicalName") or d.get("scientificName")
        ficha["clase"] = d.get("class")
        # Todos os nomes vulgares, non os sesenta primeiros.
        #
        # Pedíanse 60 e o merlo ten 257. O nome galego, «Merlo común», está
        # na posición 77, así que non aparecía nunca e 204 concellos
        # publicaban «Turdus merula». E a resposta dicía `endOfRecords:
        # false`, é dicir, o propio servidor avisaba de que quedaba máis e
        # non se lía. É o mesmo erro que o do paxinador (ADR-0103) noutro
        # sitio: fiarse dun tope en vez de mirar se rematou.
        resultados: list[dict] = []
        desprazamento = 0
        while True:
            v = c.get(VERNACULOS.format(clave=clave),
                      params={"limit": 200, "offset": desprazamento}).json()
            lote = v.get("results") or []
            resultados.extend(lote)
            if v.get("endOfRecords") or not lote or desprazamento > 2000:
                break
            desprazamento += len(lote)
        # Só galego. Se non hai, queda o nome científico.
        #
        # Antes había un respaldo ao castelán, e o resultado era que na ficha
        # aparecía «Zampullín Común» ou «Alondra Común» ao lado de «merlo» e
        # «lavandeira». Son sete nomes en corenta e cinco entradas, pero
        # nunha interface que está enteira en galego un nome castelán non se
        # le como un respaldo: lese como un erro noso.
        #
        # `Ardea cinerea` non é peor ca «Garza Real»: é máis honesto, porque
        # non finxe ser o nome de aquí. E cando o GBIF ten o galego, que é o
        # caso das 257 especies máis vistas, non se nota a diferenza.
        nomes = [
            x["vernacularName"] for x in resultados
            if x.get("language") == "glg" and x.get("vernacularName")
        ]
        if nomes:
            ficha["vulgar"] = nomes[0]
    except (httpx.HTTPError, ValueError, KeyError):
        pass
    memoria[clave] = ficha
    return ficha


def _gardar(ruta: Path, instante: dt.datetime, por_concello: dict,
            total_galicia: int | None = None) -> None:
    """Escribe o servido.

    OLLO coa historia deste ficheiro: había outro escritor máis abaixo, con
    notas máis coidadas ca estas, e estaba dentro dun `if False:`. Levaba
    quen sabe canto sen executarse, así que a advertencia de que a suma dos
    313 concellos non é un total rexional estaba escrita e non se publicaba
    nunca. Retirouse o bloque morto e o que quedaba bo veu para aquí.
    """
    ruta.write_text(json.dumps({
        "actualizado": instante.date().isoformat(),
        "fonte": "GBIF — Global Biodiversity Information Facility "
                 "(observacións agregadas por concello)",
        "atribucion": "GBIF.org · consulta de ocorrencias",
        "url_fonte": "https://www.gbif.org/",
        "clase_evidencia": "investigacion_academica",
        "nota": "Observacións rexistradas, non censo: onde hai máis xente "
                "mirando hai máis rexistros. Santiago encabeza a lista porque "
                "ten universidade, non porque teña máis natureza. Non se "
                "publica ningunha coordenada de observación.",
        "nota_metodo": (
            "Consúltase concello a concello cun polígono simplificado, e iso "
            "fai que os bordos se solapen un pouco: unha observación que cae "
            "nun linde responde ás consultas dos dous concellos. Por iso hai "
            "dúas cifras e non unha. `suma_concellos` é boa para a ficha de "
            "cada concello e non é un total de Galicia. `total_galicia` é a "
            "resposta que dá o propio GBIF cando se lle pregunta pola rexión "
            "enteira, e é a que se publica como cifra do país."),
        "nota_licenza": "Cada rexistro de GBIF ten a súa licenza (CC0, CC BY "
                        "ou CC BY-NC). Aquí non se redistribúe ningún "
                        "rexistro: son feitos agregados derivados deles.",
        "concellos_consultados": len(por_concello),
        "total_galicia": total_galicia,
        "suma_concellos": sum(v["obs"] for v in por_concello.values()),
        "por_concello": dict(sorted(por_concello.items())),
    }, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def ingerir_natureza(
    raiz: Path,
    rexistro: RexistroFontes | None = None,
    limite: int | None = None,
    continuar: bool = True,
) -> dict:
    """313 consultas son oito minutos de rede: ten que poder retomarse.

    `continuar=True` le o que xa hai en natureza.json e salta eses concellos.
    Un proceso que morre pola metade non obriga a empezar de cero, e sobre
    todo non deixa un ficheiro coa metade dos concellos parecendo completo.
    """
    rexistro = rexistro or RexistroFontes.cargar()
    fonte_utilizable(rexistro[FONTE_ID])

    instante = dt.datetime.now(dt.timezone.utc)
    destino = raiz / "data" / "bronze" / FONTE_ID / instante.strftime("%Y-%m-%dT%H%M%SZ")
    destino.mkdir(parents=True, exist_ok=True)

    web = raiz / "apps" / "web" / "public" / "datos"
    concellos = json.loads((web / "concellos.geojson").read_text(encoding="utf-8"))["features"]
    if limite:
        concellos = concellos[:limite]

    memoria_especies: dict[str, dict] = {}
    por_concello: dict[str, dict] = {}
    ruta_saida = web / "natureza.json"
    if continuar and ruta_saida.exists():
        previo = json.loads(ruta_saida.read_text(encoding="utf-8"))
        por_concello.update(previo.get("por_concello", {}))
        if por_concello:
            print(f"    (retomando: xa había {len(por_concello)} concellos)", flush=True)
    sen_poligono: list[str] = []
    # Unha soa pregunta: «cantas observacións hai en Galicia». `ESP.12_1` é
    # o identificador de Galicia en GADM, que é a división que o GBIF usa
    # para responder por rexión. Comprobouse que as catro provincias
    # (ESP.12.1_1 a ESP.12.4_1) suman exactamente esta cifra.
    total_galicia: int | None = None
    fallos: list[str] = []

    with httpx.Client(timeout=120.0, headers={"User-Agent": UA}) as c:
        try:
            rg = c.get(BUSCA, params={"gadmGid": "ESP.12_1", "limit": 0})
            if rg.status_code == 200:
                total_galicia = rg.json().get("count")
        except (httpx.HTTPError, ValueError):
            total_galicia = None
        for i, f in enumerate(concellos, 1):
            ine = f["properties"]["ine"]
            nome = f["properties"]["n"]
            if ine in por_concello:
                continue
            wkt = _wkt_do_concello(f)
            if not wkt:
                sen_poligono.append(nome)
                continue
            try:
                r = c.get(BUSCA, params=[
                    ("geometry", wkt), ("limit", 0),
                    ("facet", "speciesKey"), ("facetLimit", 8),
                    ("facet", "classKey"), ("facetLimit", 8),
                ])
                r.raise_for_status()
                d = r.json()
            except (httpx.HTTPError, ValueError):
                fallos.append(nome)
                continue

            facetas = {x["field"]: x["counts"] for x in d.get("facets", [])}
            top = []
            for b in facetas.get("SPECIES_KEY", [])[:8]:
                ficha = _nome_da_especie(c, b["name"], memoria_especies)
                if not ficha["cientifico"]:
                    continue
                top.append({
                    "n": ficha["vulgar"] or ficha["cientifico"],
                    "sci": ficha["cientifico"],
                    "cl": GRUPOS.get(ficha["clase"] or "", ficha["clase"]),
                    "obs": b["count"],
                })
            por_concello[ine] = {"obs": d["count"], "top": top}
            # Gárdase cada 20: se isto morre, o traballo feito queda feito.
            if len(por_concello) % 20 == 0:
                _gardar(ruta_saida, instante, por_concello, total_galicia)
            if i % 25 == 0 or i == len(concellos):
                print(f"    {i}/{len(concellos)} concellos · "
                      f"{sum(v['obs'] for v in por_concello.values()):,} observacións",
                      flush=True)
            time.sleep(0.25)

    (destino / "por-concello.json").write_text(
        json.dumps(por_concello, ensure_ascii=False), encoding="utf-8"
    )
    total = sum(v["obs"] for v in por_concello.values())
    _gardar(ruta_saida, instante, por_concello, total_galicia)
    manifesto = {
        "fonte": FONTE_ID,
        "ingerido_o": instante.isoformat(timespec="seconds"),
        "concellos": len(por_concello),
        "observacions": total,
        "especies_resoltas": len(memoria_especies),
        "sen_poligono": sen_poligono,
        "fallos": fallos,
        "nota_metodo": "Unha consulta por concello co polígono simplificado; "
                       "nos concellos con illas úsase a peza continental máis "
                       "grande, así que os illotes non contan.",
    }
    (destino / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return manifesto
