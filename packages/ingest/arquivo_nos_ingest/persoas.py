"""
Persoas por concello — vía Wikidata.

Estratexia en dous pasos, aprendida dun timeout real de WDQS (a consulta
con etiquetas e ocupacións devolveu 9 MB truncados aos 60 s):

  1. SPARQL MÍNIMO por provincia: só (persoa, código INE do concello), sen
     etiquetas. Rápido e pequeno. O vínculo é P19 (lugar de nacemento) a
     calquera lugar dentro do concello (P131*), que captura nacementos
     rexistrados a nivel de parroquia ou aldea.
  2. wbgetentities por lotes de 50: etiquetas (gl→es→en), nacemento (P569),
     morte (P570), ocupación (P106) e artigo na Galipedia. A Action API non
     ten o timeout de WDQS.

ADR-0003: Wikidata ENLAZA, non afirma. Cada persoa liga á súa entidade e ao
seu artigo; a clase de evidencia é a de ligazón externa, e as datas amósanse
como as declara Wikidata.

§17/§25: para persoas vivas só se usan datos públicos evidentes (nome,
ocupación, artigo); nada de residencias nin datos sensibles.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import time
from collections import defaultdict
from pathlib import Path

import httpx

from .alias import ine_vixente
from .fontes import RexistroFontes, fonte_utilizable

from .familias import ORDE, familia_de

FONTE_ID = "wikidata"

UA = "ArquivoNos/0.1 (proxecto de memoria territorial de Galicia; contacto: https://arquivonos.com)"
SPARQL = "https://query.wikidata.org/sparql"
API = "https://www.wikidata.org/w/api.php"
PROVINCIAS = ["15", "27", "32", "36"]
TOPE_FICHA = 60
PAUSA_S = 0.5


# WDQS é un servizo público compartido e falla de tres maneiras distintas,
# as tres vistas nunha soa tarde: 502, conexión pechada a medias, e —a máis
# traizoeira— **200 cun JSON truncado**, que non se detecta ata que o
# decodificador peta na liña 110.909.
#
# As tres son a mesma cousa: o servizo está ocupado. Reintentar con espera
# crecente non é un apaño, é o protocolo. O que si sería un apaño é atrapar
# a excepción e seguir con menos datos: unha provincia que non responde non
# é unha provincia sen persoas, e servir iso sería dicir que en Lugo non
# naceu ninguén.
INTENTOS = 4


def _sparql_provincia(cliente: httpx.Client, prefixo: str) -> list[tuple[str, str]]:
    consulta = f"""
    SELECT DISTINCT ?p ?ine WHERE {{
      ?mun wdt:P772 ?ine .
      FILTER(STRSTARTS(?ine, "{prefixo}"))
      ?lugar (wdt:P131*) ?mun .
      ?p wdt:P19 ?lugar .
    }}"""
    for intento in range(1, INTENTOS + 1):
        try:
            r = cliente.get(SPARQL, params={"query": consulta, "format": "json"})
            r.raise_for_status()
            datos = r.json()
            break
        except (httpx.HTTPError, json.JSONDecodeError) as e:
            if intento == INTENTOS:
                raise
            espera = 5 * 2 ** (intento - 1)
            print(f"      provincia {prefixo}: {type(e).__name__}, "
                  f"reintento {intento} de {INTENTOS - 1} en {espera} s", flush=True)
            time.sleep(espera)
    filas = datos["results"]["bindings"]
    return [
        (f["p"]["value"].rsplit("/", 1)[-1], f["ine"]["value"])
        for f in filas
        if len(f["ine"]["value"]) == 5
    ]


def _sparql_lote(cliente: httpx.Client, prefixo: str) -> list[tuple[str, str]]:
    """Unha provincia, pedida en anacos.

    A consulta por provincia deixou de caber. A Coruña devolvía sempre
    2.392.064 caracteres exactos e o JSON remataba a medias: non era un
    corte ao chou senón un tope do servizo, e o corpus medrou ata pasalo.
    Reintentar non arranxa nada cando o problema é o tamaño.

    Así que a provincia pídese por dez, polo terceiro díxito do código INE:
    «150», «151»… «159». A unión é a mesma, cada anaco entra folgado, e o
    día que Wikidata volva medrar chega con partir por catro díxitos.

    Isto **non** debe recuperarse de fallos calando: se un anaco non
    responde, non hai resultado. Un concello sen persoas e un concello que
    non se puido preguntar son cousas distintas, e servilas igual sería
    dicir que alí non naceu ninguén.
    """
    saída: list[tuple[str, str]] = []
    for díxito in "0123456789":
        saída.extend(_sparql_provincia(cliente, prefixo + díxito))
        time.sleep(0.4)
    return saída


# Wikidata di canta precisión ten cada data: 11 é o día, 10 o mes, 9 o ano,
# 8 a década, 7 o século. Por debaixo de 9 o valor gárdase igual como
# «+1900-00-00», que ao cortalo por catro caracteres dá un ano redondo con
# pinta de exacto. Non o é: é «o século XIX» escrito noutro formato.
#
# Servíase como ano exacto, e por iso a tarxeta chegou a imprimir
# «xornalista · 1900 a 1897»: dezaseis persoas morrían antes de nacer e
# corenta e dúas pasaban dos cento quince anos, todas con anos redondos.
# Sen precisión non se pode dicir o ano, así que non se di.
PRECISION_ANO = 9


def _ano(valor: tuple[str, int] | None) -> int | None:
    if not valor:
        return None
    cru, precision = valor
    if precision < PRECISION_ANO:
        return None
    try:
        # os anos negativos (a.C.) veñen como -0123-...
        if cru.startswith("-"):
            return -int(cru[1:5])
        return int(cru[:4])
    except ValueError:
        return None


def _entidades(cliente: httpx.Client, qids: list[str]) -> dict[str, dict]:
    """wbgetentities por lotes de 50; devolve dict QID → datos crus."""
    out: dict[str, dict] = {}
    for i in range(0, len(qids), 50):
        lote = qids[i : i + 50]
        for intento in range(1, INTENTOS + 1):
            try:
                r = cliente.get(API, params={
                    "action": "wbgetentities", "ids": "|".join(lote),
                    "props": "labels|claims|sitelinks",
                    "languages": "gl|es|en",
                    # Sen `sitefilter`. Pedíase só `glwiki`, e con iso
                    # perdíase o dato que fai falta para escoller: **en
                    # cantas Wikipedias ten artigo esta persoa**. Non é unha
                    # opinión sobre quen importa, é un reconto, e vén na
                    # mesma resposta que xa se pedía.
                    #
                    # A resposta medra, pero segue sendo unha chamada por
                    # cada cincuenta persoas: non hai unha petición máis.
                    "format": "json",
                })
                r.raise_for_status()
                out.update(r.json().get("entities", {}))
                break
            except (httpx.HTTPError, json.JSONDecodeError) as e:
                if intento == INTENTOS:
                    raise
                time.sleep(5 * 2 ** (intento - 1))
                print(f"      lote {i // 50}: {type(e).__name__}, reintento "
                      f"{intento} de {INTENTOS - 1}", flush=True)
        time.sleep(PAUSA_S)
    return out


def _valor_tempo(ent: dict, prop: str) -> tuple[str, int] | None:
    """A data e canto se pode fiar dela. Sen o segundo, o primeiro engana."""
    for c in ent.get("claims", {}).get(prop, []):
        v = c.get("mainsnak", {}).get("datavalue", {}).get("value", {})
        if isinstance(v, dict) and v.get("time"):
            return v["time"].lstrip("+"), int(v.get("precision") or 0)
    return None


def _primeiro_qid(ent: dict, prop: str) -> str | None:
    for c in ent.get("claims", {}).get(prop, []):
        v = c.get("mainsnak", {}).get("datavalue", {}).get("value", {})
        if isinstance(v, dict) and v.get("id"):
            return v["id"]
    return None


def _etiqueta(ent: dict) -> str | None:
    labels = ent.get("labels", {})
    for lang in ("gl", "es", "en"):
        if lang in labels:
            return labels[lang]["value"]
    return None


def ingerir_persoas(raiz: Path, rexistro: RexistroFontes | None = None) -> dict:
    rexistro = rexistro or RexistroFontes.cargar()
    fonte = rexistro[FONTE_ID]
    fonte_utilizable(fonte)

    instante = dt.datetime.now(dt.timezone.utc)
    destino = raiz / "data" / "bronze" / "wikidata-persoas" / instante.strftime("%Y-%m-%dT%H%M%SZ")
    destino.mkdir(parents=True, exist_ok=True)

    with httpx.Client(timeout=180.0, headers={"User-Agent": UA}) as c:
        pares: list[tuple[str, str]] = []
        for prov in PROVINCIAS:
            filas = _sparql_lote(c, prov)
            pares.extend(filas)
            print(f"    provincia {prov}: {len(filas)} pares persoa-concello", flush=True)
            time.sleep(1.0)

        por_persoa: dict[str, set[str]] = defaultdict(set)
        for qid, ine in pares:
            por_persoa[qid].add(ine)
        qids = sorted(por_persoa)
        print(f"    {len(qids)} persoas únicas; descargando entidades…", flush=True)

        # Os pares, gardados co resto do bronce.
        #
        # Non estaban, e faltaban. `entidades.json` di quen é cada persoa
        # pero non de que concello: iso vivía só na memoria do proceso. Así
        # que o día que WDQS deu 502 (e dá: é un servizo público con cota),
        # cambiar a maneira de escoller as sesenta biografías dunha ficha
        # obrigaba a volver descargar as catorce mil, ou a agardar.
        #
        # O bronce está para isto. Se está o bronce, a escolla pódese refacer
        # cantas veces faga falta sen pedirlle nada a ninguén.
        (destino / "pares.json").write_text(
            json.dumps(pares, ensure_ascii=False), encoding="utf-8"
        )

        entidades = _entidades(c, qids)
        (destino / "entidades.json").write_text(
            json.dumps(entidades, ensure_ascii=False), encoding="utf-8"
        )

        # etiquetas das ocupacións, nun segundo paso pequeno
        ocupacions: set[str] = set()
        for ent in entidades.values():
            q = _primeiro_qid(ent, "P106")
            if q:
                ocupacions.add(q)
        etiquetas_ocu = {
            q: _etiqueta(e)
            for q, e in _entidades(c, sorted(ocupacions)).items()
        }

    por_concello: dict[str, list[dict]] = defaultdict(list)
    for qid, ines in por_persoa.items():
        ent = entidades.get(qid)
        if not ent or "missing" in ent:
            continue
        nome = _etiqueta(ent)
        if not nome:
            continue
        nac = _ano(_valor_tempo(ent, "P569"))
        mor = _ano(_valor_tempo(ent, "P570"))
        # Se as dúas datas non poden ser certas á vez, non se serve ningunha.
        # Escoller unha sería decidir cal está mal, e iso non se sabe.
        if nac is not None and mor is not None and not (0 <= mor - nac <= 115):
            nac = mor = None
        ocu_q = _primeiro_qid(ent, "P106")
        ligazons = ent.get("sitelinks", {})
        art = ligazons.get("glwiki", {}).get("title")
        rexistro_p = {
            "q": qid,
            "n": nome,
            "nac": nac,
            "mor": mor,
            "ocu": etiquetas_ocu.get(ocu_q) if ocu_q else None,
            "gl": art,
            # En cantas Wikipedias hai un artigo sobre esta persoa.
            #
            # Serve para escoller cales caben na ficha, e faino sen que
            # ninguén opine. Contar as edicións lingüísticas non é medir a
            # importancia de alguén: é medir canta xente, en cantos idiomas,
            # se molestou en escribir sobre ela. Iso é comprobable, e para
            # decidir que sesenta de mil cincocentas caben nunha ficha, é o
            # único criterio que non inventa nada.
            #
            # Non se ordena por isto: ordénase por data, coma sempre. Isto
            # decide **quen entra**, non quen vai primeiro.
            "w": sum(1 for k in ligazons if k.endswith("wiki")),
        }
        for ine in ines:
            # Wikidata segue dando o código de antes das fusións de 2013 e
            # 2016. Sen traducilo, esas persoas non aparecían en ningún sitio.
            por_concello[ine_vixente(ine)].append(rexistro_p)

    web = raiz / "apps" / "web" / "public" / "datos" / "persoas"
    web.mkdir(parents=True, exist_ok=True)
    for old in web.glob("*.json"):
        old.unlink()
    resumo: dict[str, int] = {}
    cortados = 0
    for ine, persoas in por_concello.items():
        resumo[ine] = len(persoas)

        # ── Cales caben, e por que este orde e non o outro ────────────────
        #
        # Isto ordenaba por data e collía os sesenta primeiros. Con mil
        # cincocentas setenta e catro biografías, A Coruña ensinaba sesenta
        # persoas e **a máis recente nacera en 1826**. Vigo cortaba en 1875 e
        # Santiago en 1819. Sete mil oitenta persoas quedaban fóra das fichas,
        # e todas eran modernas: a orde cronolóxica máis un tope non é un
        # criterio, é un filtro por século que ninguén escolleu.
        #
        # Agora escóllense por canta xente escribiu sobre elas, que é un
        # reconto e non unha opinión, e **despois** ordénanse por data para
        # lelas. O corte deixa de ter século.
        #
        # Pero o reconto só non chega, e vese á primeira: coas Wikipedias a
        # secas, cinco dos seis primeiros de Vigo eran futbolistas, e Ángel
        # Carracedo, que dirixe a xenética forense deste país, quedaba por
        # debaixo dun xogador da Segunda. Non é que o reconto minta: é que
        # mide o alcance internacional dun oficio, e o fútbol tenno enorme.
        #
        # Así que a cota é **por familia e por roldas**: un de letras, un de
        # artes, un de ciencia, un de poder, un do pobo, e volta a empezar.
        # Dentro de cada familia manda o reconto. Unha familia que se esgota
        # cédelle o sitio ás demais, así que non se perde ningunha praza.
        #
        # Isto non decide quen importa máis. Decide que a ficha dun concello
        # non pode ser unha aliñación.
        cestas: dict[str, list] = {f: [] for f in ORDE}
        sen_familia: list = []
        for p in persoas:
            f = familia_de(p["ocu"])
            (cestas[f] if f else sen_familia).append(p)
        for f in ORDE:
            cestas[f].sort(key=lambda p: (-p["w"], p["nac"] is None, p["nac"] or 9999))
        sen_familia.sort(key=lambda p: (-p["w"], p["nac"] is None, p["nac"] or 9999))

        quedan: list = []
        # As roldas. Cando xa non queda ninguén clasificado, énchese co
        # resto, que tamén son persoas deste concello.
        while len(quedan) < TOPE_FICHA:
            antes = len(quedan)
            for f in ORDE:
                if cestas[f] and len(quedan) < TOPE_FICHA:
                    quedan.append(cestas[f].pop(0))
            if len(quedan) == antes:
                break
        while len(quedan) < TOPE_FICHA and sen_familia:
            quedan.append(sen_familia.pop(0))

        cortados += len(persoas) - len(quedan)
        quedan.sort(key=lambda p: (p["nac"] is None, p["nac"] or 0))

        (web / f"{ine}.json").write_text(
            json.dumps(quedan, ensure_ascii=False), encoding="utf-8"
        )

    (raiz / "apps" / "web" / "public" / "datos" / "persoas-resumo.json").write_text(
        json.dumps({
            "actualizado": instante.date().isoformat(),
            "fonte": "Wikidata (ligazón, non afirmación — ADR-0003)",
            "licenza": "CC0",
            "por_concello": dict(sorted(resumo.items())),
        }, ensure_ascii=False),
        encoding="utf-8",
    )

    manifesto = {
        "fonte": "wikidata-persoas",
        "ingerido_o": instante.isoformat(timespec="seconds"),
        "persoas": len(por_persoa),
        "concellos": len(resumo),
        "sha256_entidades": hashlib.sha256(
            (destino / "entidades.json").read_bytes()
        ).hexdigest(),
    }
    (destino / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return manifesto
