"""
Atlas Lingüístico Galego: as maneiras de dicir as cousas.

## O que hai, e o que non

Convén dicir primeiro o que este módulo **non** dá, porque a tentación de
prometer un mapa dialectal é grande e sería mentira.

O ALGa percorreu 167 puntos de Galicia, Asturias e o Bierzo entre 1974 e
1976 cun cuestionario de 2.711 preguntas. Ese traballo publicouse **en
papel**, mapa a mapa. O que o ILG ten en liña é o *índice* dos volumes
publicados: dille que o mapa «Noitebra» é o 14b do volume IV, na páxina 61,
e lista todas as formas que nel aparecen. Pero **non di que punto dixo que
forma**. A xeografía queda nos libros.

Polo tanto, con isto non se pode debuxar onde se di «cans», «cas» ou
«cais». Debuxar esa fronteira a ollo sería inventala, e non se fai.

## O que si dá, que non é pouco

Dá o compendio: para cada concepto, todas as maneiras de nomealo que se
recolleron en Galicia. Vinte e unha para dicir «amencer». Dezaseis para
dicir que a noite está pechada, entre elas «noite de cans» e «noite de
alpabardas». É un dicionario da imaxinación dun país, e cabe nun buscador.

E dá o camiño ao papel: quen queira o mapa de verdade sabe o volume e a
páxina exactas onde está.

## Como se colle

O propio ILG ofrece cada volume como Excel (`?v=N&l=1&e=0`). Úsase esa
canle, que é a que eles poñen, e non se rasca o HTML. Oito peticións.

## Licenza

Permiso expreso do Instituto da Lingua Galega (USC) por correo, xullo de
2026, para usar os datos citando a fonte. Atribución obrigatoria:
«Atlas Lingüístico Galego · Instituto da Lingua Galega (USC)».
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import unicodedata
from collections import defaultdict
from pathlib import Path

import httpx

from .fontes import RexistroFontes, fonte_utilizable

FONTE_ID = "alga-ilg"
UA = ("ArquivoNos/0.1 (proxecto de memoria territorial de Galicia; "
      "contacto: https://arquivonos.com)")
INDICES = "https://ilg.usc.es/indices/"

# Os oito volumes publicados, cos títulos e anos que dá a páxina de créditos
# do propio índice. Non se deducen do contido: trinta e cinco anos de traballo
# entre o primeiro e o último, e o menos que se pode facer é nomealos ben.
VOLUMES = {
    1: ("Morfoloxía verbal", 1990),
    2: ("Morfoloxía non verbal", 1995),
    3: ("Fonética", 1999),
    4: ("Léxico. Tempo atmosférico e cronolóxico", 2003),
    5: ("Léxico. O ser humano (I)", 2005),
    6: ("Léxico. Terra, plantas e árbores", 2016),
    7: ("Léxico. O ser humano (II)", 2020),
    8: ("Léxico. O ser humano (III)", 2025),
}

CITA = ("Xulio Sousa Fernández: Índices do Atlas Lingüístico Galego. "
        "<http://ilg.usc.gal/indices/>")


def _chan(t: str) -> str:
    """Sen acentos e en minúsculas, para poder buscar como se saiba."""
    return "".join(ch for ch in unicodedata.normalize("NFD", (t or "").lower())
                   if unicodedata.category(ch) != "Mn")


def _ler_volume(datos: bytes) -> list[dict]:
    """O Excel dun volume → unha fila por forma, co seu mapa.

    O ficheiro repite o título do mapa só na primeira fila e deixa as
    seguintes en branco, así que hai que arrastralo cara abaixo.
    """
    import xlrd

    libro = xlrd.open_workbook(file_contents=datos)
    folla = libro.sheet_by_index(0)
    saida: list[dict] = []
    actual: dict = {}
    for f in range(1, folla.nrows):
        cel = [str(folla.cell_value(f, c)).strip() for c in range(folla.ncols)]
        titulo, forma, num, vol, px = (cel + ["", "", "", "", ""])[:5]
        if titulo:
            actual = {"mapa": titulo, "num": num, "volume": vol, "paxina": px}
        if not forma or not actual:
            continue
        saida.append({**actual, "forma": forma})
    return saida


def ingerir_alga(raiz: Path, rexistro: RexistroFontes | None = None) -> dict:
    rexistro = rexistro or RexistroFontes.cargar()
    fonte_utilizable(rexistro[FONTE_ID])

    instante = dt.datetime.now(dt.timezone.utc)
    destino = raiz / "data" / "bronze" / FONTE_ID / instante.strftime("%Y-%m-%dT%H%M%SZ")
    destino.mkdir(parents=True, exist_ok=True)

    filas: list[dict] = []
    sinaturas: dict[str, str] = {}
    with httpx.Client(timeout=240.0, follow_redirects=True,
                      headers={"User-Agent": UA}) as c:
        for v in sorted(VOLUMES):
            r = c.get(INDICES, params={"v": v, "l": 1, "e": 0})
            if r.status_code != 200 or len(r.content) < 4096:
                print(f"  volume {v}: sen datos ({r.status_code})", flush=True)
                continue
            bruto = destino / f"volume-{v}.xls"
            bruto.write_bytes(r.content)
            sinaturas[bruto.name] = hashlib.sha256(r.content).hexdigest()
            lote = _ler_volume(r.content)
            for x in lote:
                x["volume_n"] = v
            filas.extend(lote)
            print(f"  volume {v} ({VOLUMES[v][0]}): {len(lote):,} formas",
                  flush=True)

    # Agrúpase por mapa: un concepto, e todo o que a xente dixo para nomealo.
    por_mapa: dict[tuple, list[str]] = defaultdict(list)
    ficha: dict[tuple, dict] = {}
    for x in filas:
        chave = (x["volume_n"], x["num"], x["mapa"])
        if x["forma"] not in por_mapa[chave]:
            por_mapa[chave].append(x["forma"])
        ficha.setdefault(chave, x)

    conceptos = []
    for (vn, num, mapa), formas in sorted(por_mapa.items()):
        conceptos.append({
            "c": mapa,                       # o concepto: «Amencer»
            "f": sorted(formas, key=_chan),  # como se di
            "v": vn,                         # volume
            "m": num,                        # número de mapa no volume
            "p": ficha[(vn, num, mapa)].get("paxina", ""),
        })

    web = raiz / "apps" / "web" / "public" / "datos"
    web.mkdir(parents=True, exist_ok=True)
    (web / "fala.json").write_text(json.dumps({
        "actualizado": instante.date().isoformat(),
        "fonte": "Atlas Lingüístico Galego (ALGa)",
        "atribucion": "Atlas Lingüístico Galego · Instituto da Lingua Galega (USC)",
        "cita": CITA,
        "url_fonte": "https://ilg.usc.es/indices/",
        "clase_evidencia": "obra_academica",
        # Sen permiso expreso: os índices publícanse coa súa cita e coa
        # ligazón.
        "enquisa": {
            "puntos": 167, "desde": 1974, "ata": 1976, "preguntas": 2711,
            "onde": "Galicia, o occidente de Asturias e o Bierzo",
        },
        "aviso": "Isto é o índice dos volumes publicados, non a enquisa. "
                 "Sábese que formas se recolleron para cada concepto, pero "
                 "non que punto dixo cada unha: esa información está nos "
                 "mapas impresos, e por iso indícase o volume e a páxina.",
        "volumes": {str(k): {"t": t, "ano": a} for k, (t, a) in VOLUMES.items()},
        "conceptos": conceptos,
    }, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    manifesto = {
        "fonte": FONTE_ID,
        "ingerido_o": instante.isoformat(timespec="seconds"),
        "formas": len(filas),
        "conceptos": len(conceptos),
        "sha256": sinaturas,
    }
    (destino / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifesto
