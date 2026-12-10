"""
Bestiario galego — os seres míticos desde Wikidata (lente LENDAS).

A investigación de 2026-07-29 atopou ~39 ítems ligados á mitoloxía galega
(Q3331663) en Wikidata: Meiga, Moura, Santa Compaña, Urco, Apalpador,
Nubeiro, Maruxaina, Vákner… CC0, o esqueleto legal perfecto.

ADR-0003 á letra: isto ENLAZA, non afirma. Cada ser trae a súa descrición
de Wikidata/Galipedia e liga ao artigo; a clase de evidencia é a de lenda
(§3.2: nunca un feito). As imaxes (P18) están en Commons: cada unha coa súa
licenza na páxina do ficheiro, á que se liga.
"""

from __future__ import annotations

import datetime as dt
import json
import time
from pathlib import Path
from urllib.parse import quote

import httpx

from .fontes import RexistroFontes, fonte_utilizable

UA = "ArquivoNos/0.1 (proxecto de memoria territorial de Galicia; contacto: https://arquivonos.com)"
SPARQL = "https://query.wikidata.org/sparql"
API = "https://www.wikidata.org/w/api.php"

CONSULTA = """
SELECT DISTINCT ?s WHERE {
  { ?s wdt:P2596 wd:Q3331663 . }
  UNION { ?s wdt:P361 wd:Q3331663 . }
  UNION { ?s wdt:P135 wd:Q3331663 . }
  UNION { ?s wdt:P1080 wd:Q3331663 . }
}"""


def _miniatura_commons(ficheiro: str, largo: int = 420) -> str:
    return (f"https://commons.wikimedia.org/wiki/Special:FilePath/"
            f"{quote(ficheiro)}?width={largo}")


def ingerir_bestiario(raiz: Path, rexistro: RexistroFontes | None = None) -> dict:
    rexistro = rexistro or RexistroFontes.cargar()
    fonte = rexistro["wikidata"]
    fonte_utilizable(fonte)

    instante = dt.datetime.now(dt.timezone.utc)
    destino = raiz / "data" / "bronze" / "wikidata-bestiario" / instante.strftime("%Y-%m-%dT%H%M%SZ")
    destino.mkdir(parents=True, exist_ok=True)

    with httpx.Client(timeout=120.0, headers={"User-Agent": UA}) as c:
        r = c.get(SPARQL, params={"query": CONSULTA, "format": "json"})
        r.raise_for_status()
        qids = sorted({
            f["s"]["value"].rsplit("/", 1)[-1]
            for f in r.json()["results"]["bindings"]
        })
        (destino / "sparql.json").write_bytes(r.content)

        entidades: dict = {}
        for i in range(0, len(qids), 50):
            r2 = c.get(API, params={
                "action": "wbgetentities", "ids": "|".join(qids[i : i + 50]),
                "props": "labels|descriptions|claims|sitelinks",
                "languages": "gl|es|en", "sitefilter": "glwiki",
                "format": "json",
            })
            r2.raise_for_status()
            entidades.update(r2.json().get("entities", {}))
            time.sleep(0.5)
        (destino / "entidades.json").write_text(
            json.dumps(entidades, ensure_ascii=False), encoding="utf-8"
        )

    seres = []
    for qid, ent in entidades.items():
        if "missing" in ent:
            continue
        labels = ent.get("labels", {})
        nome = next(
            (labels[l]["value"] for l in ("gl", "es", "en") if l in labels), None
        )
        if not nome:
            continue
        descr = ent.get("descriptions", {})
        desc = next(
            (descr[l]["value"] for l in ("gl", "es", "en") if l in descr), None
        )
        imaxe = None
        for claim in ent.get("claims", {}).get("P18", []):
            v = claim.get("mainsnak", {}).get("datavalue", {}).get("value")
            if isinstance(v, str):
                imaxe = v
                break
        art = ent.get("sitelinks", {}).get("glwiki", {}).get("title")
        seres.append({
            "q": qid,
            "n": nome,
            "d": desc,
            "img": _miniatura_commons(imaxe) if imaxe else None,
            "img_paxina": (f"https://commons.wikimedia.org/wiki/File:{quote(imaxe)}"
                           if imaxe else None),
            "gl": art,
        })
    seres.sort(key=lambda s: s["n"].lower())

    web = raiz / "apps" / "web" / "public" / "datos"
    (web / "bestiario.json").write_text(
        json.dumps({
            "actualizado": instante.date().isoformat(),
            "fonte": "Wikidata (datos estruturados CC0) · imaxes: Wikimedia Commons, licenza por ficheiro",
            "clase_evidencia": "lenda",
            "nota": "Ligazón e desambiguación (ADR-0003): cada ser liga á "
                    "Galipedia ou a Wikidata; isto non é un catálogo etnográfico "
                    "propio senón o esqueleto estruturado dispoñible en aberto.",
            "seres": seres,
        }, ensure_ascii=False),
        encoding="utf-8",
    )
    return {"seres": len(seres),
            "con_imaxe": sum(1 for s in seres if s["img"]),
            "con_artigo": sum(1 for s in seres if s["gl"])}
