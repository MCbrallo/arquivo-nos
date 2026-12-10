"""
Europeana: o fondo de Galiciana pola porta legal.

Galiciana —a biblioteca dixital de Galicia— **veta o raspado
automático** no seu `robots.txt`.
Non se raspa. Pero publica en Europeana, que ten unha API feita para
consultarse, e alí hai **570.387 rexistros seus**: 336.061 da biblioteca e
234.326 do *Arquivo Dixital de Galicia*, unha colección distinta que non pasa
por Hispana e que doutro xeito non entraría por ningunha vía.

**A consulta.** Non se colle todo e despois se reparte: pregúntase concello a
concello con `title:"Nome"` acotado aos fondos galegos. Dá resultados moito
máis limpos que a busca en texto libre —Allariz pasa de 320 ruidosos a 169
pertinentes— e son 313 peticións en vez de 5.704.

**Os dereitos gárdanse peza a peza, e importan.** Do fondo de Galiciana en
Europeana só **257.197 son dominio público**; 298.507 son CC BY-NC-ND e
14.683 seguen en dereitos. Con `meta.uso_comercial: false` os NC son
admisibles, pero o **ND segue prohibindo transformar**: eses pódense citar e
ligar, nunca reproducir nin recortar. A ficha diferénciao.

**A clave nunca vai no repositorio.** Lese de `EUROPEANA_KEY`. Xa houbo unha
filtración de chave nun proxecto anterior e non se repite.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import time
from collections import Counter
from pathlib import Path

import httpx

from .segredos import clave as credencial
from .fontes import RexistroFontes, fonte_utilizable

FONTE_ID = "europeana"
UA = ("ArquivoNos/0.1 (proxecto de memoria territorial de Galicia; "
      "contacto: https://arquivonos.com)")
BUSCA = "https://api.europeana.eu/record/v2/search.json"

# Os tres fondos galegos que interesan. Sen este filtro, «Cangas» trae
# material de media Europa.
FONDOS = (
    '(DATA_PROVIDER:"Galiciana: Digital Library of Galicia"'
    ' OR DATA_PROVIDER:"Galiciana. Arquivo Dixital de Galicia"'
    ' OR DATA_PROVIDER:"Virtual Library of Historical Press")'
)
POR_CONCELLO = 8

# Que se pode facer con cada peza. O ND é o que manda: prohibe transformar.
def _limpo(url: str | None) -> str | None:
    """A ligazón sen os parámetros de seguimento, que levan a clave dentro.

    Europeana devolve o `guid` de cada peza rematado en
    `?utm_source=api&utm_medium=api&utm_campaign=<a-túa-clave>`. Gardábase tal
    cal, así que **a credencial acababa no dato servido ao navegador e nunha
    maqueta versionada**: 303 veces en `maquetas/atlas.html`, 2.248 en
    `europeana.json` e 544 en `europeana-imaxes.json`.

    Ninguén a puxo alí a man. Chegou pegada a un campo que parecía inocente,
    que é exactamente como se filtran as claves. Os `utm_` son só medición de
    quen manda tráfico: quitalos non cambia a onde leva a ligazón.
    """
    if not url:
        return url
    corte = url.split("?", 1)
    if len(corte) == 1:
        return url
    base, consulta = corte
    quedan = [p for p in consulta.split("&") if not p.startswith("utm_")]
    return base + ("?" + "&".join(quedan) if quedan else "")


def _dereitos(url: str | None) -> tuple[str, bool]:
    u = (url or "").lower()
    if "publicdomain" in u or "/zero/" in u:
        return ("dominio público", True)
    if "nc-nd" in u or "by-nd" in u:
        return ("só citar e ligar", False)
    if "/by-nc" in u:
        return ("reutilizable, non comercial", True)
    if "/by-sa" in u or "/by/" in u:
        return ("reutilizable", True)
    if "rightsstatements.org" in u and "/inc" in u:
        return ("en dereitos", False)
    return ("sen declarar", False)


def ingerir_europeana(
    raiz: Path,
    rexistro: RexistroFontes | None = None,
    limite: int | None = None,
    continuar: bool = True,
) -> dict:
    rexistro = rexistro or RexistroFontes.cargar()
    fonte_utilizable(rexistro[FONTE_ID])

    clave = credencial("EUROPEANA_KEY",
                       "colleitar os fondos dixitais de Europeana")

    instante = dt.datetime.now(dt.timezone.utc)
    destino = raiz / "data" / "bronze" / FONTE_ID / instante.strftime("%Y-%m-%dT%H%M%SZ")
    destino.mkdir(parents=True, exist_ok=True)
    web = raiz / "apps" / "web" / "public" / "datos"

    concellos = [
        (e["ine"], e["n"])
        for e in json.loads((web / "indice.json").read_text(encoding="utf-8"))
        if e["tipo"] == "concello"
    ]
    if limite:
        concellos = concellos[:limite]

    ruta = web / "europeana.json"
    por_concello: dict[str, dict] = {}
    if continuar and ruta.exists():
        por_concello = json.loads(ruta.read_text(encoding="utf-8")).get("por_concello", {})
        if por_concello:
            print(f"    (retomando: xa había {len(por_concello)} concellos)", flush=True)

    dereitos_totais: Counter = Counter()
    with httpx.Client(timeout=90.0, follow_redirects=True,
                      headers={"User-Agent": UA}) as c:
        for i, (ine, nome) in enumerate(concellos, 1):
            if ine in por_concello:
                continue
            r = c.get(BUSCA, params={
                "query": f'title:"{nome}" AND {FONDOS}',
                "rows": POR_CONCELLO, "wskey": clave, "profile": "minimal",
            })
            if r.status_code == 429:
                print("    límite de ritmo: agardando 60 s", flush=True)
                time.sleep(60)
                continue
            if r.status_code != 200:
                if i == 1:
                    raise RuntimeError(
                        f"Europeana devolveu {r.status_code} na primeira consulta: "
                        f"{r.text[:200]}"
                    )
                continue

            d = r.json()
            pezas = []
            for x in d.get("items", []):
                url_dereitos = (x.get("rights") or [None])[0]
                etiqueta, utilizable = _dereitos(url_dereitos)
                dereitos_totais[etiqueta] += 1
                pezas.append({
                    "t": (x.get("title") or ["—"])[0][:150],
                    "a": (x.get("year") or [None])[0],
                    "quen": (x.get("dataProvider") or [None])[0],
                    "url": _limpo(x.get("guid") or (x.get("edmIsShownAt") or [None])[0]),
                    "der": etiqueta,
                    "ver": utilizable,
                })
            # A marca de ambigüidade NON se pon aquí: ponse despois, en
            # scripts/marcar-ambiguos.py, porque precisa a microtoponimia e o
            # censo enteiros e ten que poder recalcularse sen repetir a rede.
            por_concello[ine] = {"n": d.get("totalResults", 0), "pezas": pezas}

            if i % 40 == 0 or i == len(concellos):
                _gardar(ruta, instante, por_concello, dereitos_totais)
                print(f"    {i}/{len(concellos)} concellos · "
                      f"{sum(v['n'] for v in por_concello.values()):,} pezas atopadas",
                      flush=True)
            time.sleep(0.2)

    _gardar(ruta, instante, por_concello, dereitos_totais)
    manifesto = {
        "fonte": FONTE_ID,
        "ingerido_o": instante.isoformat(timespec="seconds"),
        "concellos": len(por_concello),
        "pezas_atopadas": sum(v["n"] for v in por_concello.values()),
        "dereitos_na_mostra": dict(dereitos_totais),
    }
    (destino / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return manifesto


def _gardar(ruta: Path, instante: dt.datetime, por_concello: dict,
            dereitos: Counter) -> None:
    temporal = ruta.with_suffix(".json.parcial")
    temporal.write_text(json.dumps({
        "actualizado": instante.date().isoformat(),
        "fonte": "Europeana — fondos de Galiciana, do Arquivo Dixital de "
                 "Galicia e da Biblioteca Virtual de Prensa Histórica",
        "atribucion": "Europeana · cada peza coa institución que a custodia",
        "url_fonte": "https://www.europeana.eu/",
        "clase_evidencia": "evidencia_documental",
        "nota": "Pezas co nome do concello no título. Pode incluír homónimos, "
                "aínda que o filtro por fondo galego reduce moito o ruído.",
        "nota_dereitos": "Cada peza di que se pode facer con ela. «Só citar e "
                         "ligar» son as CC BY-NC-ND: existen e vense aquí, "
                         "pero non se poden reproducir nin recortar.",
        "dereitos_na_mostra": dict(dereitos),
        "por_concello": dict(sorted(por_concello.items())),
    }, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    temporal.replace(ruta)


def ingerir_europeana_imaxes(
    raiz: Path,
    rexistro: RexistroFontes | None = None,
    limite: int | None = None,
    continuar: bool = True,
) -> dict:
    """O retrato histórico de cada lugar: SÓ imaxes, SÓ reutilizables.

    A primeira colleita pedía todo tipo de peza e tiraba a miniatura, así que
    a plataforma sabía QUE existía «Betanzos. El Peirao» pero non podía
    ensinala. Esta pide `TYPE:IMAGE` con `reusability:open` —dominio público
    ou licenzas abertas— e garda a vista previa (`edmPreview`), que Europeana
    serve para iso. Fotografías antigas, gravados, planos: o retrato do lugar
    ANTES, que ningunha foto de Commons de 2015 pode dar.

    Os dereitos séguense gardando peza a peza: `reusability:open` xa filtra,
    pero a etiqueta amosada sae do campo real, non da fe.
    """
    rexistro = rexistro or RexistroFontes.cargar()
    fonte_utilizable(rexistro[FONTE_ID])

    clave = credencial("EUROPEANA_KEY",
                       "colleitar os retratos de época de Europeana")

    instante = dt.datetime.now(dt.timezone.utc)
    destino = raiz / "data" / "bronze" / FONTE_ID / (
        instante.strftime("%Y-%m-%dT%H%M%SZ") + "-imaxes"
    )
    destino.mkdir(parents=True, exist_ok=True)
    web = raiz / "apps" / "web" / "public" / "datos"

    concellos = [
        (e["ine"], e["n"])
        for e in json.loads((web / "indice.json").read_text(encoding="utf-8"))
        if e["tipo"] == "concello"
    ]
    if limite:
        concellos = concellos[:limite]

    # As fotografías antigas titúlanse co nome da ÉPOCA: «Orense» dá 70
    # imaxes onde «Ourense» dá cero, e «La Coruña» dá 363. Os nomes
    # históricos xa os temos, dos censos do INE — é o mesmo truco que
    # multiplicou a Gazeta. Pregúntase polo oficial e polos da época e
    # xúntase, coa peza deduplicada pola súa ligazón.
    historicos: dict[str, list[str]] = {}
    try:
        censos = json.loads((web / "censos.json").read_text(encoding="utf-8"))
        for ine, serie in censos.get("series", {}).items():
            historicos[ine] = [
                n for n in (serie.get("nomes_historicos") or []) if n
            ][:3]
    except (OSError, ValueError):
        pass

    ruta = web / "europeana-imaxes.json"
    por_concello: dict[str, dict] = {}
    if continuar and ruta.exists():
        por_concello = json.loads(ruta.read_text(encoding="utf-8")).get("por_concello", {})
        if por_concello:
            print(f"    (retomando: xa había {len(por_concello)} concellos)", flush=True)

    dereitos_totais: Counter = Counter()
    with httpx.Client(timeout=90.0, follow_redirects=True,
                      headers={"User-Agent": UA}) as c:
        for i, (ine, nome) in enumerate(concellos, 1):
            if ine in por_concello:
                continue
            nomes = [nome] + [n for n in historicos.get(ine, []) if n != nome]
            pezas, vistos = [], set()
            total = 0
            fallou = False
            # Unha busca soa cos nomes en alternativa, e non unha por nome.
            #
            # Facendo tres buscas e sumando os seus `totalResults`, as pezas
            # que casan con dous nomes contábanse dúas veces: Ourense buscaba
            # «Ourense», «Orense» e «Orense (Provincia)», e unha foto titulada
            # «Orense» aparece nas tres. As PEZAS si se deduplicaban pola súa
            # ligazón, pero o reconto que se publica non, así que a cifra
            # grande e a lista dicían cousas distintas.
            #
            # Europeana entende `OR` dentro do campo, así que a mesma
            # pregunta faise unha vez e o total vén xa sen repetir.
            consulta = " OR ".join(f'title:"{n}"' for n in nomes)
            for n_busca in [nome]:
                r = c.get(BUSCA, params={
                    "query": f"({consulta}) AND TYPE:IMAGE AND {FONDOS}",
                    "reusability": "open",
                    "rows": 24, "wskey": clave, "profile": "minimal",
                })
                if r.status_code == 429:
                    print("    límite de ritmo: agardando 60 s", flush=True)
                    time.sleep(60)
                    fallou = True
                    break
                if r.status_code != 200:
                    if i == 1:
                        raise RuntimeError(
                            f"Europeana devolveu {r.status_code}: {r.text[:200]}"
                        )
                    fallou = True
                    break
                d = r.json()
                total = d.get("totalResults", 0)
                for x in d.get("items", []):
                    vista = (x.get("edmPreview") or [None])[0]
                    url = x.get("guid")
                    if not vista or url in vistos:
                        continue      # sen miniatura non hai retrato
                    vistos.add(url)
                    etiqueta, utilizable = _dereitos((x.get("rights") or [None])[0])
                    dereitos_totais[etiqueta] += 1
                    pezas.append({
                        "t": (x.get("title") or ["—"])[0][:150],
                        "a": (x.get("year") or [None])[0],
                        "quen": (x.get("dataProvider") or [None])[0],
                        "url": _limpo(url),
                        "img": _limpo(vista),
                        "der": etiqueta,
                        # Con que nome se atopou: «Orense» nunha foto de 1900
                        # é dato, non erro.
                        # Con que nome apareceu. Cunha busca soa non o di a
                        # petición, así que se busca no propio título, que é
                        # onde casou.
                        "como": next(
                            (n for n in nomes[1:]
                             if n.lower() in ((x.get("title") or [""])[0] or "").lower()),
                            None),
                    })
                time.sleep(0.2)
            if fallou:
                continue
            por_concello[ine] = {"n": total, "pezas": pezas[:12]}
            if i % 40 == 0 or i == len(concellos):
                _gardar_imaxes(ruta, instante, por_concello, dereitos_totais)
                print(f"    {i}/{len(concellos)} concellos · "
                      f"{sum(len(v['pezas']) for v in por_concello.values()):,} retratos",
                      flush=True)
            time.sleep(0.2)

    _gardar_imaxes(ruta, instante, por_concello, dereitos_totais)
    manifesto = {
        "fonte": FONTE_ID + "-imaxes",
        "ingerido_o": instante.isoformat(timespec="seconds"),
        "concellos": len(por_concello),
        "retratos": sum(len(v["pezas"]) for v in por_concello.values()),
        "dereitos": dict(dereitos_totais),
    }
    (destino / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return manifesto


def _gardar_imaxes(ruta: Path, instante: dt.datetime, por_concello: dict,
                   dereitos: Counter) -> None:
    temporal = ruta.with_suffix(".json.parcial")
    temporal.write_text(json.dumps({
        "actualizado": instante.date().isoformat(),
        "fonte": "Europeana — imaxes históricas dos fondos galegos, "
                 "só dominio público e licenzas abertas",
        "atribucion": "Europeana · cada peza coa institución que a custodia",
        "url_fonte": "https://www.europeana.eu/",
        "clase_evidencia": "imaxe_historica",
        "nota": "Fotografías antigas, gravados e planos co nome do concello "
                "no título. A vista previa sérvea Europeana; a peza enteira "
                "está na institución, á que se liga sempre.",
        "dereitos": dict(dereitos),
        "por_concello": dict(sorted(por_concello.items())),
    }, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    temporal.replace(ruta)
