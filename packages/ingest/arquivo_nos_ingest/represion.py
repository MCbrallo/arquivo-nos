"""
Nomes e Voces: as vítimas da represión, contadas por concello.

Era o oco máis grave da plataforma. Podíase saber cantas persoas naceron en
cada concello segundo Wikidata e cantas disposicións do século XIX o
mencionan, e non se podía saber **cantas foron asasinadas nel**. Iso non era
un oco técnico: era un silencio.

**Que se publica e que non.** Publícanse RECONTOS por concello e a ligazón ao
buscador de Nomes e Voces. **Non se publica ningún nome.** Son vítimas de
asasinato con nome e apelidos, e §25 pide ese coidado: quen queira o nome que
o busque na fonte, que é onde está contextualizado e onde os investigadores
poden corrixilo. Un reconto conta o feito sen expoñer a persoa.

**Dous conceptos distintos, e non se mesturan.** O CSV trae «Natural
Concello» (onde naceu) e «Veciño Concello» (onde vivía). Non son o mesmo e a
diferenza importa: un mariñeiro de Muros asasinado en Ferrol conta distinto
segundo o que se pregunte. Gárdanse os dous.

Licenza: **CC BY-NC-SA**. Admisible porque o proxecto declarou uso non
comercial (`meta.uso_comercial: false` en data/fontes.yaml), e contaxia esa
condición ao conxunto. O `robots.txt` do sitio é `Disallow:` baleiro: permite
todo.

Codificación: **iso-8859-1**. Comprobado decodificando, non supoñendo.
"""

from __future__ import annotations

import csv
import datetime as dt
import hashlib
import io
import json
from collections import Counter
from pathlib import Path

import httpx

from .alias import ALIAS_CONCELLO, normalizar
from .fontes import RexistroFontes, fonte_utilizable

FONTE_ID = "nomes-e-voces"
UA = ("ArquivoNos/0.1 (proxecto de memoria territorial de Galicia; "
      "contacto: https://arquivonos.com)")
CSV_URL = "http://vitimas.nomesevoces.net/media/base-datos.csv"
BUSCA = "http://vitimas.nomesevoces.net/gl/buscar/?buscar="


# Mesma normalización e mesmos alias que o resto dos conectores: se cada un
# fixese a súa, «Cangas» casaría nuns e noutros non.
_norm = normalizar


def ingerir_represion(raiz: Path, rexistro: RexistroFontes | None = None) -> dict:
    rexistro = rexistro or RexistroFontes.cargar()
    fonte_utilizable(rexistro[FONTE_ID])

    instante = dt.datetime.now(dt.timezone.utc)
    destino = raiz / "data" / "bronze" / FONTE_ID / instante.strftime("%Y-%m-%dT%H%M%SZ")
    destino.mkdir(parents=True, exist_ok=True)
    web = raiz / "apps" / "web" / "public" / "datos"

    with httpx.Client(timeout=300.0, follow_redirects=True,
                      headers={"User-Agent": UA}) as c:
        r = c.get(CSV_URL)
        r.raise_for_status()
    (destino / "base-datos.csv").write_bytes(r.content)
    sha = hashlib.sha256(r.content).hexdigest()

    # O ficheiro é iso-8859-1. Compróbase: se algún día o cambian a UTF-8,
    # isto dá conta diso en vez de encher a ficha de caracteres rotos.
    codificacion = None
    for cod in ("utf-8", "iso-8859-1"):
        try:
            texto = r.content.decode(cod)
            codificacion = cod
            break
        except UnicodeDecodeError:
            continue
    if codificacion is None:
        raise RuntimeError("o CSV non decodifica nin en UTF-8 nin en iso-8859-1")

    filas = list(csv.DictReader(io.StringIO(texto)))
    if not filas or "Natural Concello" not in filas[0]:
        raise RuntimeError(
            f"o CSV non ten as columnas esperadas; cabeceira: {list(filas[0]) if filas else '—'}"
        )

    concellos = {
        _norm(e["n"]): (e["ine"], e["n"])
        for e in json.loads((web / "indice.json").read_text(encoding="utf-8"))
        if e["tipo"] == "concello"
    }

    # As fichas son de 1936 e desde entón houbo fusións: «Cerdedo»,
    # «Cotobade», «Cesuras» e «Oza dos Ríos» xa non existen como concello. A
    # ficha non está mal: cambiou o mapa, non o dato. Cóntase no concello que
    # o sucedeu, que é onde alguén iría buscalo hoxe.
    por_ine = {v[0]: v for v in concellos.values()}
    for alias, ine in ALIAS_CONCELLO.items():
        if alias not in concellos and ine in por_ine:
            concellos[alias] = por_ine[ine]

    nacidas: Counter = Counter()
    veciñas: Counter = Counter()
    sucesos: dict[str, Counter] = {}
    sen_casar: Counter = Counter()
    for f in filas:
        for columna, acumulador in (("Natural Concello", nacidas),
                                    ("Veciño Concello", veciñas)):
            bruto = (f.get(columna) or "").strip()
            if not bruto:
                continue
            casa = concellos.get(_norm(bruto))
            if not casa:
                sen_casar[bruto] += 1
                continue
            ine = casa[0]
            acumulador[ine] += 1
            if columna == "Natural Concello":
                suceso = (f.get("Suceso") or "").strip() or "sen especificar"
                sucesos.setdefault(ine, Counter())[suceso] += 1

    por_concello = {}
    for ine in set(nacidas) | set(veciñas):
        top = sucesos.get(ine, Counter()).most_common(3)
        por_concello[ine] = {
            "nadas": nacidas.get(ine, 0),
            "veciñas": veciñas.get(ine, 0),
            "sucesos": [{"t": k, "n": v} for k, v in top],
        }

    (web / "represion.json").write_text(json.dumps({
        "actualizado": instante.date().isoformat(),
        "fonte": "Nomes e Voces · Proxecto interuniversitario (HISTAGRA-USC, "
                 "UDC e UVigo) sobre a represión franquista en Galicia",
        "atribucion": "Nomes e Voces · nomesevoces.net",
        "url_fonte": "http://vitimas.nomesevoces.net/",
        "url_busca": BUSCA,
        "licenza": "CC BY-NC-SA — admisible por ser este un proxecto sen uso "
                   "comercial; contaxia esa condición ao conxunto",
        "clase_evidencia": "investigacion_academica",
        "nota": "Recontos de vítimas documentadas. NON se publican nomes: son "
                "persoas asasinadas e o seu nome está na fonte, contextualizado "
                "e onde os investigadores poden corrixilo.",
        "nota_columnas": "«Nadas aquí» é o concello de nacemento; «veciñas» o "
                         "de residencia. Non son o mesmo: unha persoa nada nun "
                         "concello e asasinada vivindo noutro conta nos dous, "
                         "e por cousas distintas.",
        "total_fichas": len(filas),
        "por_concello": dict(sorted(por_concello.items())),
    }, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    manifesto = {
        "fonte": FONTE_ID,
        "ingerido_o": instante.isoformat(timespec="seconds"),
        "codificacion": codificacion,
        "sha256": sha,
        "fichas": len(filas),
        "concellos_con_vitimas": len(por_concello),
        "nadas_asignadas": sum(nacidas.values()),
        "veciñas_asignadas": sum(veciñas.values()),
        "topónimos_sen_casar": sen_casar.most_common(12),
    }
    (destino / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return manifesto
