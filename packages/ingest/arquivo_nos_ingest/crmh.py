"""
Arquivo da Represión (CRMH da Coruña): 19.041 fichas, e por que se colle a man.

**A licenza está declarada e permite isto.** O aviso legal do sitio di, literal:
«Permítese a reprodución total ou parcial dos contidos con fins educativos,
divulgativos e de investigación, sempre que se cite de maneira expresa», e
prohibe expresamente o uso comercial. Con `meta.uso_comercial: false` entra
limpo. É das poucas fontes non oficiais que declara os termos con claridade.

**Por que 19.041 peticións e non 313.** Probouse o barato primeiro. A API REST
expón o tipo `persoa` pero non trae ningún campo de lugar, e a súa busca só
mira o título: «Betanzos» devolve 4 fichas, que son apelidos, non veciños. A
única taxonomía é `rol`. O concello vive unicamente no HTML da ficha, así que
non hai atallo. A un segundo por ficha son unhas cinco horas e media; a orde é
reanudable e garda cada 50, porque unha colleita de cinco horas que perde todo
ao cortarse non serve de nada (xa pasou con Hispana).

**Non se publica ningún nome, igual ca en Nomes e Voces.** Aquí hai vítimas de
asasinato e tamén os seus represores, con biografías que nomean a terceiros. O
que sae na plataforma é o reconto por concello e a ligazón ao arquivo, que é
quen debe contar cada historia. A diferenza con APOI é deliberada: alí o
informante nomeábase porque é atribución de quen transmitiu unha cantiga; isto
é outra cousa.

**Que engade sobre Nomes e Voces.** O propio proxecto di que parte da base da
USC, así que hai solapamento e non se suman os totais. O que non está alí é a
clasificación por rol: 636 represores e 569 guerrilleiros identificados, que é
información que ningunha outra fonte da plataforma ten.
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

FONTE_ID = "crmh-arquivo-represion"
UA = ("ArquivoNos/0.1 (proxecto de memoria territorial de Galicia; "
      "contacto: https://arquivonos.com)")
BASE = "https://represion.memoriadacoruna.gal"
LISTA = BASE + "/wp-json/wp/v2/persoa"

# «San Miguel de Montefurado, Quiroga (Lugo)» → o concello é o tramo antes do
# paréntese e despois da última coma. Cando non hai coma, o propio tramo é o
# concello: «Betanzos (A Coruña)».
LUGAR = re.compile(r"^(?P<sitio>[^(]+?)\s*\((?P<prov>[^)]+)\)")


# Cando a ficha non sabe o día de nacemento, o sitio web engade unha nota de
# axuda: «No caso de non coñecer o día e o mes de nacemento, estableceuse o
# 01/01». Non é un lugar, e sen isto 2.076 fichas daban «estableceuse o 01/01»
# como concello de nacemento. Non chegaron a asignarse mal —non casaban con
# ningún concello— pero un lugar inventado non pode saír nin no reconto.
RUÍDO = ("estableceuse o", "no caso de non coñecer", "descoñecid",
         "sen determinar", "?")


def _concello_do_lugar(bruto: str | None) -> str | None:
    if not bruto:
        return None
    m = LUGAR.match(bruto.strip())
    sitio = (m.group("sitio") if m else bruto).strip()
    baixo = sitio.lower()
    if not sitio or any(r in baixo for r in RUÍDO):
        return None
    sitio = sitio.split(",")[-1].strip()
    # un «lugar» que non ten letras, ou que é máis longo ca un topónimo
    # calquera, non é un lugar
    if not sitio or len(sitio) > 46 or not any(c.isalpha() for c in sitio):
        return None
    return sitio


# Os rótulos que estrutura a ficha. Fan falla TODOS, non só os que interesan:
# o valor dun campo remata onde empeza o seguinte rótulo, e se non se coñecen
# todos, «Situación» tráganse a palabra «Nacemento» e o lugar pérdese.
ROTULOS = (
    "Perfil histórico", "Datos persoais", "Situación", "Nacemento", "Morte",
    "Biografía", "Reportar erro", "← Volver atrás",
)
QUEREMOS = ("Nacemento", "Morte", "Situación")


def _campos(html: str) -> dict[str, str]:
    """Le os pares rótulo/valor da ficha renderizada.

    O tema monta cada dato como un bloque cun rótulo («Nacemento») seguido do
    valor, sen táboa nin microdatos, así que hai que percorrer o texto visible.
    O valor colle ata o rótulo seguinte: coller «as dúas liñas de despois» daba
    `Situación: "Procesado Nacemento"` e deixaba o lugar sen ler.
    """
    corpo = re.search(r"<body.*?</body>", html, re.S)
    if not corpo:
        return {}
    t = re.sub(r"<(script|style|svg|noscript)[^>]*>.*?</\1>", " ", corpo.group(0), flags=re.S)
    t = re.sub(r"<[^>]+>", "\n", t)
    t = t.replace("&nbsp;", " ").replace("&amp;", "&")
    liñas = [x.strip() for x in t.splitlines() if x.strip()]
    # A partir de «Xestionar o consentimento» xa é o aviso de cookies.
    for corte, x in enumerate(liñas):
        if "Xestionar o consentimento" in x:
            liñas = liñas[:corte]
            break

    saida: dict[str, str] = {}
    for i, liña in enumerate(liñas):
        if liña not in QUEREMOS or liña in saida:
            continue
        valor = []
        for x in liñas[i + 1:]:
            if x in ROTULOS:
                break
            valor.append(x)
        saida[liña] = " ".join(valor).lstrip(": ").strip()
    return saida


def ingerir_crmh(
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

    ruta = web / "represion-crmh.json"
    fichas: dict[str, dict] = {}
    if continuar and ruta.exists():
        fichas = json.loads(ruta.read_text(encoding="utf-8")).get("_fichas", {})
        if fichas:
            print(f"    (retomando: xa había {len(fichas)} fichas)", flush=True)

    with httpx.Client(timeout=90.0, follow_redirects=True,
                      headers={"User-Agent": UA}) as c:
        # 0. Os roles veñen como número de termo. Sen esta táboa gardaríase
        #    «rol: 13», que dentro dun ano non llo di a ninguén.
        roles = {
            t["id"]: t["name"]
            for t in c.get(BASE + "/wp-json/wp/v2/rol",
                           params={"per_page": 100}).json()
        }
        print(f"    roles: {sorted(roles.values())}", flush=True)

        # 1. O índice: id, rol e ligazón, 100 por petición.
        #    Son 191 peticións e minuto e medio. Unha colleita de dez horas
        #    vaise cortar e retomar varias veces, e repetir isto cada vez é
        #    castigar a un sitio pequeno por nada: gárdase e reutilízase
        #    mentres teña menos dunha semana.
        cache = raiz / "data" / "bronze" / FONTE_ID / "indice.json"
        indice: list[dict] = []
        if cache.exists():
            idade = dt.datetime.now(dt.timezone.utc).timestamp() - cache.stat().st_mtime
            if idade < 7 * 86400:
                indice = json.loads(cache.read_text(encoding="utf-8"))
                print(f"    índice en caché: {len(indice)} fichas "
                      f"({idade / 3600:.0f} h)", flush=True)

        # A condición de saída é «xa o teño», non «indice ten algo»: escribir
        # `while not indice` cortaba a paxinación na primeira páxina, porque
        # despois de estendelo xa non estaba baleiro. Trouxo 100 de 19.041 e
        # rematou dicindo que ía ben.
        hai_que_baixalo = not indice
        paxina = 1
        while hai_que_baixalo:
            r = c.get(LISTA, params={"per_page": 100, "page": paxina,
                                     "_fields": "id,link,rol,title"})
            if r.status_code != 200:
                break
            lote = r.json()
            if not lote:
                break
            indice.extend(lote)
            total = int(r.headers.get("x-wp-totalpages") or 0)
            if paxina % 10 == 0 or paxina >= total:
                print(f"    índice: {len(indice)} fichas", flush=True)
            if paxina >= total:
                break
            paxina += 1
            time.sleep(0.3)
        # A API di cantas hai. Se o que se baixou non chega, algo se cortou:
        # non se cachea un índice curto nin se segue como se nada. Isto é o
        # que faltaba cando Zenodo parou só na páxina 30 e dixo que ía ben.
        if hai_que_baixalo:
            declaradas = int(
                c.get(LISTA, params={"per_page": 1}).headers.get("x-wp-total") or 0
            )
            if declaradas and len(indice) < declaradas:
                raise RuntimeError(
                    f"o índice quedou curto: {len(indice)} de {declaradas} que "
                    f"declara a API. Non se cachea nin se continúa: revisa a "
                    f"paxinación antes de dar a colleita por boa."
                )
            cache.parent.mkdir(parents=True, exist_ok=True)
            cache.write_text(json.dumps(indice, ensure_ascii=False), encoding="utf-8")
        if limite:
            indice = indice[:limite]

        # 2. Cada ficha, polo lugar de nacemento. Isto é o que tarda.
        for i, it in enumerate(indice, 1):
            pid = str(it["id"])
            if pid in fichas:
                continue
            try:
                r = c.get(it["link"])
            except httpx.HTTPError:
                continue
            if r.status_code != 200:
                continue
            campos = _campos(r.text)
            fichas[pid] = {
                # O NOME NON SE GARDA. Só o que fai falla para contar e ligar.
                "nac": _concello_do_lugar(campos.get("Nacemento")),
                "mor": _concello_do_lugar(campos.get("Morte")),
                "sit": campos.get("Situación"),
                "rol": roles.get((it.get("rol") or [None])[0]),
            }
            if i % 50 == 0:
                _gardar(ruta, instante, fichas, concellos)
                print(f"    {i}/{len(indice)} fichas", flush=True)
            time.sleep(1.0)

    manifesto = _gardar(ruta, instante, fichas, concellos)
    manifesto["fonte"] = FONTE_ID
    manifesto["ingerido_o"] = instante.isoformat(timespec="seconds")
    manifesto["completa"] = len(fichas) >= 19000
    (destino / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return manifesto


def _gardar(ruta: Path, instante: dt.datetime, fichas: dict, concellos: dict) -> dict:
    por_concello: dict[str, dict] = {}
    sen_casar: Counter = Counter()
    for f in fichas.values():
        for onde, clave in (("nac", "nadas"), ("mor", "mortas")):
            nome = f.get(onde)
            if not nome:
                continue
            ine = concellos.get(normalizar(nome))
            if not ine:
                sen_casar[nome] += 1
                continue
            caixa = por_concello.setdefault(
                ine, {"nadas": 0, "mortas": 0, "roles": {}}
            )
            caixa[clave] += 1
            if onde == "nac" and f.get("rol"):
                caixa["roles"][str(f["rol"])] = caixa["roles"].get(str(f["rol"]), 0) + 1

    temporal = ruta.with_suffix(".json.parcial")
    temporal.write_text(json.dumps({
        "actualizado": instante.date().isoformat(),
        "fonte": "Arquivo da Represión — Comisión pola Recuperación da Memoria "
                 "Histórica da Coruña",
        "atribucion": "CRMH da Coruña · represion.memoriadacoruna.gal",
        "url_fonte": BASE + "/",
        "licenza": "reprodución permitida con fins educativos, divulgativos e "
                   "de investigación citando a fonte; uso comercial prohibido",
        "clase_evidencia": "rexistro_nominal",
        "nota": "Reconto de fichas por concello de nacemento e de morte. NON se "
                "publica ningún nome: cada historia cóntase no arquivo que a "
                "custodia, e desde aquí lígase a el.",
        "nota_solapamento": "Este arquivo parte da base de Nomes e Voces (USC), "
                            "así que os totais das dúas fontes NON se suman.",
        "total_fichas": len(fichas),
        "por_concello": dict(sorted(por_concello.items())),
        "_fichas": fichas,
    }, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    temporal.replace(ruta)

    return {
        "fichas": len(fichas),
        "concellos": len(por_concello),
        "con_lugar": sum(1 for f in fichas.values() if f.get("nac")),
        "sen_casar": sen_casar.most_common(10),
    }
