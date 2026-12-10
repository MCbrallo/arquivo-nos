"""
Coleccións da Galicia oculta — tematización do patrimonio xa ingerido.

Non hai fonte nova: as coleccións extráense por PATRÓN DE NOME sobre os
64.397 elementos publicables do Catálogo do Patrimonio Cultural (ADR-0014).
As tipoloxías oficiais non chegan (o catálogo arquitectónico vai sen
tipoloxía), pero os nomes si: "Foxo do Lobo", "Pombal de...", "Peto de
Ánimas", "Neveira", "Telleira".

Cada colección leva un texto breve de contexto: sen el, un foxo de lobo é
un punto; con el, é a caza comunal do lobo que organizou aldeas enteiras.
"""

from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path

from .patrimonio import elemento_publicable

# (clave, patrón, etiqueta en plural, o mesmo en singular co seu artigo,
#  contexto breve)
#
# O singular non é un capricho: as etiquetas son categorías e van en plural,
# e cando nun concello hai UN só elemento dun tipo a frase saía «3 pombais,
# 2 curros e 1 ferrerías e mazos». Non se pode derivar quitando o «s»: son
# «ferrerías e mazos», «petos de ánimas», «foxos de lobo». Escríbese.
COLECCIONS = [
    ("pombal", r"pombal", "Pombais", "un pombal",
     "Os pombais circulares alimentaban a casa grande: pombas para a mesa e "
     "esterco para a horta. Sinal de pazo ou reitoral preto."),
    ("peto", r"peto d", "Petos de ánimas", "un peto de ánimas",
     "Pequenos altares de encrucillada para as ánimas do purgatorio: alí "
     "deixábanse esmolas e acendíanse candeas. Relixiosidade popular pura."),
    ("muino_mare", r"mu[ií]ñ?o.{0,12}mare", "Muíños de mareas", "un muíño de mareas",
     "Moían co devalo: encoraban a auga da preamar e soltábana polo rodicio. "
     "Enxeñería mareal de séculos antes da electricidade."),
    ("foxo", r"\bfoxo", "Foxos de lobo", "un foxo de lobo",
     "Trampas comunais para o lobo: dous muros converxentes de centos de "
     "metros que remataban nun pozo. Cazatas que xuntaban parroquias enteiras."),
    ("ferreria", r"ferr[ae]r[ií]a", "Ferrerías e mazos", "unha ferrería",
     "Onde o ferro do Courel e dos Ancares se mallaba con auga: mazos, "
     "vellas siderurxias de montaña ao pé dos ríos."),
    ("curro", r"\bcurro\b", "Curros", "un curro",
     "Os recintos da rapa das bestas: unha vez ao ano báixanse os cabalos "
     "salvaxes do monte para marcar e rapar. Sabucedo é o máis sonado."),
    ("faro", r"^faro\b", "Faros", "un faro",
     "A rede de luces da costa da morte e das rías: do faro romano de "
     "Hércules aos de formigón do XX."),
    ("bateria", r"bater[ií]a", "Baterías costeiras", "unha batería costeira",
     "Artillería mirando ao mar: das defensas contra o corso inglés ás "
     "baterías do século XX nas bocas das rías."),
    ("neveira", r"neveira", "Neveiras", "unha neveira",
     "Pozos de neve na montaña: recollíase no inverno, prensábase, e "
     "vendíase xeo no verán ás vilas e aos hospitais."),
    ("telleira", r"telleira", "Telleiras", "unha telleira",
     "Fornos de tella e ladrillo a pé de barreira. Os telleiros de Dena e "
     "do Rosal ían facer a tempada a media España."),
    ("cetarea", r"cet[aá]rea", "Cetáreas", "unha cetárea",
     "Viveiros de marisco escavados na rocha intermareal, enchidos polo mar: "
     "as neveiras do percebe e da lagosta."),
    ("salina", r"\bsalin[aá]", "Salinas", "unha salina",
     "Sal mariño evaporado en pozas: as salinas do Ulló ou de Vigo "
     "abastecían a salga da sardiña."),
    ("fonte_santa", r"fonte (santa|do santo|sagrada)", "Fontes santas", "unha fonte santa",
     "Augas con virtude: fontes de santos ás que se ía polo mal do aire, "
     "da rabia ou do meigallo. Ritos que seguen vivos."),
]


def construir_ocultas(raiz: Path) -> dict:
    base = raiz / "data" / "bronze" / "ideg-patrimonio-cultural"
    lote = sorted(p for p in base.glob("*-puntos"))[-1]
    fc = json.loads((lote / "puntos.geojson").read_text(encoding="utf-8"))

    rexs = [(k, re.compile(pat, re.I), et) for k, pat, et, _sg, _ in COLECCIONS]
    saida: list[dict] = []
    contas: dict[str, int] = {k: 0 for k, *_ in COLECCIONS}

    for f in fc["features"]:
        p = f.get("properties") or {}
        g = f.get("geometry")
        nome = (p.get("NOME") or "").strip()
        if not g or not nome or not elemento_publicable(p):
            continue
        for k, rx, _et in rexs:
            if rx.search(nome):
                lon, lat = g["coordinates"][:2]
                saida.append({
                    "type": "Feature",
                    "properties": {
                        "n": nome, "c": k,
                        "pa": (p.get("PARROQUIA") or "").strip() or None,
                        "co": (p.get("CONCELLO") or "").strip() or None,
                    },
                    "geometry": {"type": "Point",
                                 "coordinates": [round(lon, 5), round(lat, 5)]},
                })
                contas[k] += 1
                break   # unha colección por elemento; a primeira gaña

    web = raiz / "apps" / "web" / "public" / "datos"
    (web / "ocultas.geojson").write_text(
        json.dumps({"type": "FeatureCollection", "features": saida}, ensure_ascii=False),
        encoding="utf-8",
    )
    (web / "ocultas-meta.json").write_text(
        json.dumps({
            "actualizado": dt.date.today().isoformat(),
            "fonte": "Catálogo do Patrimonio Cultural de Galicia (extracción por nome)",
            "atribucion": "Fonte dos datos: Xunta de Galicia",
            "nota": "Coleccións extraídas por patrón de nome sobre os elementos "
                    "publicables; pode faltar o que estea catalogado con outro nome.",
            "coleccions": [
                {"k": k, "etiqueta": et, "singular": sg, "contexto": ctx,
                 "n": contas[k]}
                for k, _pat, et, sg, ctx in COLECCIONS if contas[k] > 0
            ],
        }, ensure_ascii=False),
        encoding="utf-8",
    )
    return {"elementos": len(saida),
            "coleccions": sum(1 for v in contas.values() if v),
            "kb": (web / "ocultas.geojson").stat().st_size // 1024}
