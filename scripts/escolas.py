"""
As escolas da emigración, do silver ao servido. E a porta que as vixía.

## O que fai

Colle `data/silver/escolas.json` e deixa `datos/escolas.json` agrupado por
concello, que é como o le a ficha.

**O concello asígnase pola xeometría, e o nome usase para comprobala.** Esa
orde importa e custou unha proba: das trescentas escolas, quince tiñan o
nome e a coordenada dicindo cousas distintas, e non eran o mesmo problema.

  · **Nove eran formas do mesmo nome.** O Consello escribe o artigo detrás
    («Somozas, As») e nós diante, e ademais hai nomes históricos que xa non
    existen: «Cotobade» fusionouse con Cerdedo en 2016 e as escolas son
    anteriores. Aí non hai discrepancia ningunha: os dous teñen razón.
  · **Tres eran coordenadas mal postas na fonte.** A escola de Trabadela di
    Trabada e a coordenada cae a corenta e oito quilómetros, en Navia de
    Suarna. A de Lestedo di Boqueixón e cae en Betanzos, tamén a corenta e
    oito. Aí vale o NOME, que é o dato editorial do arquivo, e a coordenada
    vai marcada como dubidosa para que ninguén a debuxe coma se fose certa.
  · **As tres restantes son lindes**, a menos de dous quilómetros. Unha
    escola no bordo de Abadín pode caer en Mondoñedo e as dúas cousas son
    certas.

Nada disto se tapa: o que se sabe mal posto dise que está mal posto.

## O que a porta comproba

  1. **Cada escola cae dentro dun concello de Galicia.** Un punto no mar ou
     en León non se serve.
  2. **O concello da xeometría e o do Consello son o mesmo.** Onde non, dise
     cantas e cales.
  3. **A cadea de atribución viaxa co dato.** O permiso do Consello é
     expreso e condicionado: citar sempre e uso non comercial. Un ficheiro
     que perde a cita rompe a condición coa que se concedeu.
  4. **Cada escola liga á súa ficha orixinal.** É a outra metade da
     condición: non se substitúe o proxecto do Consello, lévase xente a el.

    python scripts/escolas.py
"""

from __future__ import annotations

import json
import sys
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
from rutas import Datos  # noqa: E402

WEB = Datos()
SILVER = RAIZ / "data" / "silver" / "escolas.json"
SAIDA = WEB / "escolas.json"


def chan(s: str) -> str:
    """Comparar nomes de concello sen que un artigo decida por nós.

    O Consello escribe o artigo detrás e con coma («Somozas, As»; «Pontes de
    García Rodríguez, As») e nós diante («As Somozas»). Quitalo dos dous
    lados é o único xeito de que a comparación signifique algo. A primeira
    versión disto só sacaba os artigos de unha letra e daba por discrepantes
    seis concellos que eran o mesmo escrito ao revés.
    """
    s = unicodedata.normalize("NFD", (s or "").lower())
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    s = s.replace(",", " ").strip()
    partes = s.split()
    while partes and partes[0] in ("a", "o", "as", "os"):
        partes.pop(0)
    while partes and partes[-1] in ("a", "o", "as", "os"):
        partes.pop()
    return " ".join(partes)


# Máis alá disto, a coordenada e o nome non falan do mesmo sitio. Por baixo
# é un linde: unha escola no bordo de Abadín pode caer en Mondoñedo por cen
# metros e as dúas cousas son certas.
RAIA_KM = 2.0

# As cidades desde as que se mandaron os cartos. Sete puntos, e non se
# xeocodifican: unha cidade non muda de sitio e pedirllo a un servizo sería
# unha dependencia nova para saber onde está A Habana.
CIDADES_AMERICA = {
    "A Habana": [-82.3666, 23.1136],
    "Bos Aires": [-58.3816, -34.6037],
    "Montevideo": [-56.1645, -34.9011],
    "Nova York": [-74.0060, 40.7128],
    "Río de Xaneiro": [-43.1729, -22.9068],
    "Santos": [-46.3336, -23.9608],
    "Caracas": [-66.9036, 10.4806],
    "México": [-99.1332, 19.4326],
}


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if not SILVER.exists():
        print("  · aínda non hai colleita das escolas: sáltase")
        return 0

    from shapely.geometry import Point, shape
    from shapely.strtree import STRtree

    d = json.loads(SILVER.read_text(encoding="utf-8"))
    escolas = d.get("escolas") or []

    cc = json.loads((WEB / "concellos.geojson").read_text(encoding="utf-8"))
    xeos = [shape(f["geometry"]).buffer(0) for f in cc["features"]]
    ines = [f["properties"]["ine"] for f in cc["features"]]
    arbore = STRtree(xeos)
    nomes = {e["ine"]: e["n"] for e in
             json.loads((WEB / "indice.json").read_text(encoding="utf-8"))
             if e.get("tipo") == "concello"}

    por_nome = {chan(n): i for i, n in nomes.items()}

    por_concello: dict[str, list] = {}
    fóra, discrepan, dubidosas = [], [], []

    for e in escolas:
        if e.get("lon") is None or e.get("lat") is None:
            fóra.append(f"{e.get('n')}: sen coordenada")
            continue
        p = Point(e["lon"], e["lat"])
        xeo = next((ines[i] for i in arbore.query(p) if xeos[i].contains(p)),
                   None)
        dito = e.get("concello") or ""
        polo_nome = por_nome.get(chan(dito))

        # ## Cando a coordenada e o nome non din o mesmo
        #
        # Non é sempre o mesmo problema, e por iso non se resolve sempre
        # igual:
        #
        #   · **Un nome que non casa con ningún concello de hoxe** é un
        #     nome histórico. «Cotobade» existía ata a fusión con Cerdedo en
        #     2016, e a escola é anterior: a fonte ten razón e a xeometría
        #     tamén. Vale a xeometría, que é a que sabe onde está hoxe.
        #   · **Un nome que casa, e a menos de dous quilómetros**, é un
        #     linde. Vale a xeometría.
        #   · **Un nome que casa, e a corenta e sete quilómetros**, é unha
        #     coordenada mal posta. Aí vale o NOME, que é o dato editorial
        #     do arquivo, e a coordenada márcase como dubidosa para que
        #     ninguén a debuxe coma se fose certa.
        lonxe = None
        if polo_nome and xeo and polo_nome != xeo:
            j = ines.index(polo_nome)
            lonxe = xeos[j].distance(p) * 111
        if lonxe is not None and lonxe > RAIA_KM:
            ine = polo_nome
            dubidosas.append(f"{e.get('n')}: o Consello di «{dito}» e a "
                             f"coordenada cae a {lonxe:.0f} km, en "
                             f"«{nomes.get(xeo, xeo)}». Vale o nome")
        else:
            ine = xeo
        if ine is None:
            fóra.append(f"{e.get('n')}: cae fóra de Galicia")
            continue
        if dito and chan(dito) != chan(nomes.get(ine, "")):
            discrepan.append(f"{e.get('n')}: o Consello di «{dito}» e a "
                             f"coordenada cae en «{nomes.get(ine, ine)}»")
        por_concello.setdefault(ine, []).append({
            # A coordenada dubidosa viaxa marcada. Un punto que se sabe mal
            # posto e se debuxa igual é peor ca non debuxalo.
            "coord_dubidosa": round(lonxe) if lonxe and lonxe > RAIA_KM else None,
            "n": e.get("n"),
            "hoxe": e.get("nome_actual"),
            "lugar": e.get("lugar"),
            "parroquia": e.get("parroquia"),
            "ano": e.get("ano"),
            "antes": e.get("uso_antes"),
            "agora": e.get("uso_hoxe"),
            "historia": (e.get("historia") or "")[:900] or None,
            # Quen a pagou, e de onde mandaba os cartos. A cidade sae do
            # propio nome da sociedade («Hijos de Callobre en La Habana»),
            # non se deduce de nada: se o nome non a di, non se di.
            "promotores": [{"n": x["n"], "puxo": x.get("puxo") or [],
                            "cidade": x.get("cidade")}
                           for x in (e.get("promotores") or [])][:6],
            "lon": e["lon"], "lat": e["lat"],
            "url": e.get("url"),
        })
    for v in por_concello.values():
        v.sort(key=lambda x: (x["ano"] or "zzz", x["n"] or ""))

    doc = {
        "actualizado": d.get("actualizado"),
        "fonte": d.get("fonte"),
        "autoridade": d.get("autoridade"),
        "url": d.get("url"),
        "licenza": d.get("licenza"),
        "nota": d.get("nota"),
        "nota_concello": "O concello asígnase pola coordenada, e o nome da "
                         "ficha úsase para comprobala. Onde os dous din "
                         "cousas moi distintas vale o nome, e a coordenada "
                         "vai marcada como dubidosa.",
        "total": sum(len(v) for v in por_concello.values()),
        # As cidades americanas de onde saíron os cartos, coa súa
        # coordenada, para poder debuxar a liña. As coordenadas son as das
        # cidades e non hai que buscalas en ningures: son sete, e escríbense
        # aquí porque unha cidade non muda de sitio.
        "cidades": CIDADES_AMERICA,
        "nota_cidades": "A cidade sae do nome da sociedade promotora. "
                        "Moitas non o din, así que a liña só se debuxa onde "
                        "a fonte a nomea.",
        "por_concello": por_concello,
    }
    SAIDA.write_text(json.dumps(doc, ensure_ascii=False,
                                separators=(",", ":")), encoding="utf-8")

    kb = SAIDA.stat().st_size // 1024
    con_cidade = sum(1 for v in por_concello.values() for x in v
                     if any(p.get("cidade") for p in (x.get("promotores") or [])))
    con_prom = sum(1 for v in por_concello.values() for x in v
                   if x.get("promotores"))
    print(f"  {doc['total']} escolas en {len(por_concello)} concellos · {kb} kB")
    print(f"  {con_prom} con promotor coñecido · {con_cidade} coa cidade "
          f"americana de onde saíron os cartos")

    fallos: list[str] = []
    if fóra:
        fallos += [f"{len(fóra)} escolas sen concello pola xeometría"] + fóra[:4]
    for chave in ("autoridade", "url", "licenza"):
        if not (doc.get(chave) or "").strip():
            fallos.append(f"falta «{chave}»: o permiso do Consello esixe cita, "
                          f"e sen isto a ficha non pode citalo")
    sen_url = sum(1 for v in por_concello.values() for x in v if not x["url"])
    if sen_url:
        fallos.append(f"{sen_url} escolas sen ligazón á ficha do Consello: "
                      f"a condición era levar xente ao seu proxecto")

    if dubidosas:
        print(f"  ⚠ {len(dubidosas)} coa coordenada mal posta na fonte. "
              f"Asígnanse polo nome e márcanse:")
        for x in dubidosas:
            print(f"      {x}")

    if discrepan:
        # Non é un fallo: é unha diferenza entre a fonte e a xeometría, e
        # dise. Pode ser un linde que mudou ou unha ficha cun nome vello.
        print(f"  ⚠ {len(discrepan)} onde o nome da fonte e a coordenada non "
              f"coinciden:")
        for x in discrepan[:5]:
            print(f"      {x}")

    if fallos:
        print()
        for f in fallos[:10]:
            print(f"  ✗ {f}")
        return 1
    print("\n  ✓ todas caen no seu concello e todas citan e ligan ao Consello")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
