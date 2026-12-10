"""
Gastronomía: as denominacións de orixe, do CSV transcrito a man aos lugares.

Era o único dominio sen NINGUNHA fonte. A saída non
estivo en ningunha API: o rexistro europeo (eAmbrosia) dá o nome e o texto
legal pero non a lista de concellos, que vive dentro dos pregos en PDF. O
transcribíronse a man —36 denominacións, e 422 filas que
baixan a parroquia as 9 que se delimitan así—, cada lista lida dúas veces.

**A regra de carga: casar, non forzar.** Os nomes van tal como os imprime o
prego, que non sempre coincide co Nomenclátor: «A Garda» por A Guarda,
«Sarandóns» por Sarandós, «Pinol» sen eñe. As equivalencias detectadas na
transcrición aplícanse aquí como táboa explícita; o que aínda así non case
infórmase e déixase fóra, porque un dato forzado ao sitio equivocado parece
un dato (ADR-0063).

**Que sae.** `gastronomia.json` con tres vistas: por concello (que
denominacións o tocan e como), por parroquia (para cando a ficha parroquial
exista: Doade poderá dicir «estás en Amandi»), e as 14 de ámbito «toda
Galicia», que non se reparten: dicir que o Queixo Tetilla é de todos os 313
concellos non é información, é ruído.
"""

from __future__ import annotations

import csv
import json
import sys
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
# ── onde vive cada cousa ─────────────────────────────────────────────────
# `WEB / "toponimia"` non devolve o mesmo ca `WEB / "figuras"`: os tres
# grandes viven fóra do que se serve (ver scripts/rutas.py). Isto resólvese
# aquí para que ningún dos cen sitios que usan `WEB / algo` teña que sabelo.
sys.path.insert(0, str(RAIZ / "scripts"))
from rutas import Datos  # noqa: E402
WEB = Datos()
MANUAL = RAIZ / "data" / "manual"
sys.path.insert(0, str(RAIZ / "packages" / "ingest"))

from arquivo_nos_ingest.alias import ALIAS_CONCELLO, normalizar  # noqa: E402
from arquivo_nos_ingest.fontes import RexistroFontes, fonte_utilizable  # noqa: E402

# O prego imprime → o Nomenclátor di. AS CLAVES VAN XA NORMALIZADAS (sen
# acentos nin artigo inicial), porque a táboa aplícase DESPOIS de normalizar:
# a primeira versión tiña «a garda» como clave e normalizar() quitáballe o
# artigo antes de mirar a táboa, así que non casaba nunca.
# Cada entrada vén das NOTAS da transcrición ou de comprobar o Nomenclátor;
# unha equivalencia sen orixe documentada non se engade.
EQUIVALENCIAS = {
    "garda": "guarda",                          # prego Rías Baixas 2024
    "sarandons": "sarandos",                    # prego Betanzos 2018
    "pinol": "pinol",                           # xa sen eñe ao quitar acentos
    "fiz de rozas": "san fiz de rozas",         # prego sen o «San»

    "augas mestas": "augasmestas",              # prego en dúas palabras
    "pobra de brollon": "pobra do brollon",
    "parada do sil": "parada de sil",
    "san lorenzo de fustans": "san lourenzo de fustans",  # BOE castelanizado
    # Comprobadas contra o Nomenclátor o 30/07/2026:
    "caldelas de tui": "caldelas de mino",      # a parroquia mudou de nome
    "pexegueiro": "pesegueiro",                 # x/s
    "bamonde": "baamonde",                      # aa
    "vilacoba": "vilacova",                     # b/v
    "castrelo de abaixo": "castrelos de abaixo",  # o Nomenclátor di plural
    "castrelo de cima": "castrelos de cima",
    "santo tome": "san tome das olas",          # nome completo no Nomenclátor
    "san xian de insua": "san xillao de insua",   # Xián/Xillao, mesmo santo
    "santiago de arriba": "santiago da riba",     # Arriba/A Riba
    "vilacha": "vilacha de salvadur",             # só aparece na Pobra do Brollón
    "ribas de sil": "san clodio de ribas de sil", # a parroquia leva o San Clodio
    "reigada": "raigada",                         # ei/ai
    "san facundo de ribas de mino": "san fagundo de ribas de mino",  # c/g
    "chandrexa": "chandrexa de sil",              # o Nomenclátor di o nome longo
    "castro caldelas": "castro de caldelas",      # coma o concello (ALIAS_CONCELLO)
    "san martino de suarna": "san martin de suarna",  # Martiño/Martín
    "pobra de navia": "proba de navia",           # Pobra/Proba
}

# O que se sabe que NON vai casar e por que: o BOE de 2009 chama «parroquias»
# a zonas urbanas de Ourense que o Nomenclátor non recolle. Non é un fallo de
# casamento, é a fonte; quedan fóra e infórmase sen contalos como erro.
AUSENTES_DOCUMENTADOS = {
    "cabeza de vaca", "santiago das caldas", "tras do hospital",
}


def _clave(t: str) -> str:
    """Normalización para casar: a compartida, máis o propio dos pregos.

    «S. Miguel» expándese a «San Miguel» e o «y» castelán do BOE pasa a «e»
    («Fumaces y A Trepa» → «Fumaces e A Trepa»).
    """
    t = (t or "").replace("S. ", "San ").replace(" y ", " e ")
    n = normalizar(t)
    n = "".join(c for c in unicodedata.normalize("NFD", n)
                if unicodedata.category(c) != "Mn")
    return EQUIVALENCIAS.get(n, n)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    rexistro = RexistroFontes.cargar()
    fonte_utilizable(rexistro["dop-ixp-manual"])

    idx = json.loads((WEB / "indice.json").read_text(encoding="utf-8"))
    concellos = {}
    for e in idx:
        if e["tipo"] == "concello":
            concellos[_clave(e["n"])] = e["ine"]
    for alias, ine in ALIAS_CONCELLO.items():
        concellos.setdefault(_clave(alias), ine)

    # Parroquias: (ine, nome sen advocación) → uri. «Cabanas (San Xián)»
    # cásase como «cabanas» dentro do seu concello. E TAMÉN se rexistra a
    # forma advocación-diante —«santa marina de barcala»— porque é como
    # escriben os pregos: o Nomenclátor di «Barcala (Santa Mariña)» e o prego
    # «Santa Mariña de Barcala». É unha regra xeral, non un parche por caso.
    # setdefault: se un nome directo e un reconstruído colidisen, gaña o
    # directo, que é o oficial.
    parroquias: dict[tuple[str, str], str] = {}
    reconstruidas: dict[tuple[str, str], str] = {}
    for e in idx:
        if e["tipo"] != "parroquia":
            continue
        nome = e["n"].split("(")[0].strip()
        parroquias[(e["ine"], _clave(nome))] = e["uri"]
        if "(" in e["n"]:
            advocacion = e["n"].split("(", 1)[1].rstrip(")").strip()
            reconstruidas[(e["ine"], _clave(f"{advocacion} de {nome}"))] = e["uri"]
    for k, v in reconstruidas.items():
        parroquias.setdefault(k, v)

    sen_casar: list[str] = []

    # 1. Nivel concello: as 36 denominacións
    with open(MANUAL / "dop-ixp-concellos.csv", encoding="utf-8") as f:
        denos = list(csv.DictReader(f, delimiter=";"))

    por_concello: dict[str, list] = {}
    toda_galicia: list[dict] = []
    # As que non se poden pintar por concellos e TAMPOUCO son de toda
    # Galicia. Hoxe hai unha soa, e a regra vella metíaa no saco
    # equivocado: «sen concellos» non quere dicir «todo o país».
    #
    # O prego do mexillón delimita cinco rías (Ares-Sada, Muros-Noia,
    # Arousa, Pontevedra e Vigo) e os polígonos de bateas de dentro, e
    # limita a depuración e a expedición ás provincias da Coruña e
    # Pontevedra: Lugo e Ourense quedan fóra. É unha xeometría do mar,
    # non un conxunto de concellos, e dicir «toda Galicia» era falso.
    no_mar: list[dict] = []
    for d in denos:
        resumo = (d.get("ambito_resumen") or "").lower()
        caixa = {"n": d["denominacion"], "t": d["tipo"], "p": d["produto"]}
        if "toda galicia" in resumo:
            toda_galicia.append(caixa)
            continue
        if not (d.get("concellos") or "").strip():
            no_mar.append({**caixa, "onde": d.get("ambito_resumen") or ""})
            continue
        for nome in d["concellos"].split("|"):
            ine = concellos.get(_clave(nome))
            if not ine:
                sen_casar.append(f"concello «{nome}» ({d['denominacion']})")
                continue
            por_concello.setdefault(ine, []).append(caixa)

    # 2. Nivel parroquia: as 422 filas das 9 delimitadas así
    with open(MANUAL / "dop-ixp-parroquias.csv", encoding="utf-8") as f:
        filas = list(csv.DictReader(f, delimiter=";"))

    por_parroquia: dict[str, list] = {}
    parciais: dict[str, dict] = {}   # ine → {deno → alcance}, para a ficha
    for r in filas:
        ine = concellos.get(_clave(r["concello"]))
        if not ine:
            sen_casar.append(f"concello «{r['concello']}» ({r['denominacion']})")
            continue
        rexo = {"n": r["denominacion"], "sub": r["subzona"] or None,
                "alc": r["alcance"]}
        if r["alcance"] == "concello-enteiro" or not (r["parroquia"] or "").strip():
            parciais.setdefault(ine, {})[r["denominacion"]] = rexo
            continue
        uri = parroquias.get((ine, _clave(r["parroquia"])))
        if not uri:
            if _clave(r["parroquia"]) in AUSENTES_DOCUMENTADOS:
                continue          # zona urbana que o BOE chama parroquia
            sen_casar.append(
                f"parroquia «{r['parroquia']}» de {r['concello']} "
                f"({r['denominacion']})"
            )
            continue
        por_parroquia.setdefault(uri, []).append(rexo)

    (WEB / "gastronomia.json").write_text(json.dumps({
        "actualizado": "2026-07-30",
        "fonte": "Pregos oficiais das DOP e IXP (MAPA, DOG e BOE), "
                 "transcritos a man",
        "atribucion": "MAPA / Xunta de Galicia / BOE · cada denominación coa "
                      "URL do seu prego en data/manual/",
        "licenza": "reutilización de información do sector público (Lei 37/2007)",
        "clase_evidencia": "delimitacion_oficial",
        "nota": "Unha denominación por parroquia di que a parroquia está na "
                "zona delimitada, NON que todo o seu territorio sexa apto: os "
                "pregos limitan aos terreos que o órgano de control considere "
                "aptos. Vale para a ficha, non para cartografar viñedo.",
        "denominacions": len(denos),
        "toda_galicia": toda_galicia,
        "no_mar": no_mar,
        "por_concello": {k: v for k, v in sorted(por_concello.items())},
        "por_parroquia": {k: v for k, v in sorted(por_parroquia.items())},
    }, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    print(f"  {len(denos)} denominacións · {len(por_concello)} concellos · "
          f"{len(por_parroquia)} parroquias con denominación · "
          f"{len(toda_galicia)} de toda Galicia · {len(no_mar)} no mar")
    if sen_casar:
        print(f"  sen casar ({len(sen_casar)}):")
        for x in sen_casar[:12]:
            print(f"     · {x}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
