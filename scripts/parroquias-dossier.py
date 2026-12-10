"""
O dossier parroquial: a ficha baixa das 313 ás 4.098.

A idea é «sinala calquera lugar de Galicia» e ata hoxe só os concellos
tiñan ficha: 313 de 40.288 lugares buscables. As 3.785 parroquias voaban no
mapa e amosaban a ficha do concello que as contén, cunha nota que dicía
«mentres non haxa ficha propia (Fase 3)». Isto é a Fase 3.

**Por que agora e non antes: os datos xa baixan sós.** Desde a unificación
do vocabulario todo elemento leva `pa`, e o que entrou esta semana tamén:
o patrimonio e a toponimia veñen con parroquia de fábrica, o arquivo oral
escribe «Concello - Parroquia - Lugar», e a gastronomía casou 365 parroquias
por URI contra os pregos oficiais. Este script só xunta o que xa está.

**Un ficheiro por concello, non 3.785 nin un só.** Quen mira unha parroquia
está nese concello e vai mirar as do lado: un ficheiro por concello é unha
petición que trae as irmás de balde. Un único ficheiro global serían varios
MB no arranque, que é o que ADR-0057 acaba de desfacer.

**O casamento é o de sempre: por nome normalizado dentro do concello,
informando do que non casa.** O APOI escribe «Abellá» onde o Nomenclátor di
«Abellá (San Estevo)», e escribe o artigo detrás («Cabezo, O»), que xa está
resolto en `alias.normalizar` desde ADR-0061.
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
# ── onde vive cada cousa ─────────────────────────────────────────────────
# `WEB / "toponimia"` non devolve o mesmo ca `WEB / "figuras"`: os tres
# grandes viven fóra do que se serve (ver scripts/rutas.py). Isto resólvese
# aquí para que ningún dos cen sitios que usan `WEB / algo` teña que sabelo.
sys.path.insert(0, str(RAIZ / "scripts"))
from rutas import Datos  # noqa: E402
WEB = Datos()
sys.path.insert(0, str(RAIZ / "packages" / "ingest"))

from arquivo_nos_ingest.alias import (  # noqa: E402
    clave_de_busca, formas_de_parroquia, formas_laxas_de_parroquia, normalizar,
)

ALDEAS = "Entidades de poboación do nomenclátor"
MAX_MOSTRA = 6


def _casar(clave2uri: dict, ine: str, nome: str) -> str | None:
    """Da forma máis fiel á máis laxa; a primeira que exista gaña."""
    for k in clave_de_busca(nome):
        uri = clave2uri.get((ine, k))
        if uri:
            return uri
    return None


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    idx = json.loads((WEB / "indice.json").read_text(encoding="utf-8"))
    # (ine, nome normalizado) → uri; e a ficha base de cada parroquia
    clave2uri: dict[tuple[str, str], str] = {}
    fichas: dict[str, dict] = {}
    parroquias = [e for e in idx if e["tipo"] == "parroquia"]
    # DÚAS pasadas, e a orde importa: primeiro TODAS as formas fortes de
    # TODAS as parroquias, despois as laxas (a cola sen advocación). Cando
    # ían xuntas, a cola de «San Martiño de Oleiros» rexistrada antes
    # bloqueaba unha parroquia «Oleiros» de seu, e 23 fichas quedaron
    # baleiras en silencio.
    for e in parroquias:
        for forma in formas_de_parroquia(e["n"]):
            clave2uri.setdefault((e["ine"], forma), e["uri"])
        fichas[e["uri"]] = {
            "n": e["n"], "ine": e["ine"],
            "patrimonio": 0, "patrimonio_mostra": [],
            "toponimos": 0, "aldeas": [],
            "oral": [], "gastronomia": [],
            # `c` é o punto ao que voa o mapa e `b` o cadro no que encaixala.
            # Vanse encher máis abaixo coa xeometría real.
            "c": None, "b": None,
        }
    for e in parroquias:
        for forma in formas_laxas_de_parroquia(e["n"]):
            clave2uri.setdefault((e["ine"], forma), e["uri"])

    # 1. Patrimonio e toponimia: levan `pa` de fábrica
    sen_pa = Counter()
    for dirn, campo in (("patrimonio", "patrimonio"), ("toponimia", "toponimos")):
        for f in (WEB / dirn).glob("*.geojson"):
            try:
                doc = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            for ft in doc["features"]:
                pr = ft["properties"]
                uri = _casar(clave2uri, pr.get("ine"), pr.get("pa") or "")
                if not uri:
                    if pr.get("pa"):
                        sen_pa[dirn] += 1
                    continue
                caixa = fichas[uri]
                if campo == "patrimonio":
                    caixa["patrimonio"] += 1
                    if len(caixa["patrimonio_mostra"]) < MAX_MOSTRA and pr.get("n"):
                        caixa["patrimonio_mostra"].append(pr["n"])
                else:
                    caixa["toponimos"] += 1
                    if pr.get("t") == ALDEAS and pr.get("n"):
                        caixa["aldeas"].append(pr["n"])

    # 2. O arquivo oral: «Concello - Parroquia - Lugar»
    oral = json.loads((WEB / "oral.json").read_text(encoding="utf-8"))
    ines_por_nome = {}
    for e in idx:
        if e["tipo"] == "concello":
            ines_por_nome[normalizar(e["n"])] = e["ine"]
    orais_casadas = 0
    for pid, p in oral.get("_pezas", {}).items():
        lugar = p.get("lugar") or ""
        tramos = [x.strip() for x in lugar.split(" - ")]
        if len(tramos) < 2:
            continue
        ine = ines_por_nome.get(normalizar(tramos[0]))
        if not ine:
            continue
        uri = _casar(clave2uri, ine, tramos[1])
        if not uri:
            continue
        caixa = fichas[uri]
        if len(caixa["oral"]) < MAX_MOSTRA and p.get("t"):
            caixa["oral"].append({
                "id": pid, "t": p["t"], "inf": p.get("inf"), "data": p.get("data"),
            })
        orais_casadas += 1

    # 3. Gastronomía: xa vén casada por URI dos pregos
    gastro = json.loads((WEB / "gastronomia.json").read_text(encoding="utf-8"))
    for uri, denos in gastro.get("por_parroquia", {}).items():
        if uri in fichas:
            fichas[uri]["gastronomia"] = denos

    # 4. Onde está cada unha
    #
    # Sen isto a lista de parroquias é unha lista de nomes, e o que a xente
    # quere ao ler «Santaia de Abegondo» é ver onde cae. Gárdase o punto ao
    # que voar e o cadro que a contén, non a xeometría: debuxar as
    # trescentas mil coordenadas dun concello para acender unha parroquia
    # sería mover moito para amosar pouco.
    from shapely.geometry import shape

    sen_xeo = 0
    for g in sorted((WEB / "parroquias").glob("*.geojson")):
        for ft in json.loads(g.read_text(encoding="utf-8"))["features"]:
            uri = ft["properties"].get("uri")
            if uri not in fichas:
                continue
            xeo = shape(ft["geometry"])
            p = xeo.representative_point()
            x0, y0, x1, y1 = xeo.bounds
            fichas[uri]["c"] = [round(p.x, 5), round(p.y, 5)]
            fichas[uri]["b"] = [round(x0, 4), round(y0, 4), round(x1, 4), round(y1, 4)]
    sen_xeo = sum(1 for c in fichas.values() if not c["c"])
    if sen_xeo:
        print(f"  ⚠ {sen_xeo} parroquias sen xeometría: non se poderán amosar no mapa")

    # 5. Un ficheiro por concello
    destino = WEB / "parroquias-dossier"
    destino.mkdir(exist_ok=True)
    for old in destino.glob("*.json"):
        old.unlink()
    por_ine: dict[str, dict] = {}
    for uri, c in fichas.items():
        por_ine.setdefault(c["ine"], {})[uri] = c
    for ine, mapa in por_ine.items():
        (destino / f"{ine}.json").write_text(
            json.dumps(mapa, ensure_ascii=False, separators=(",", ":")),
            encoding="utf-8",
        )

    con_algo = sum(
        1 for c in fichas.values()
        if c["patrimonio"] or c["toponimos"] or c["oral"] or c["gastronomia"]
    )
    print(f"  {len(fichas)} parroquias · {con_algo} con contido "
          f"({con_algo * 100 // len(fichas)}%) · {len(por_ine)} ficheiros")
    print(f"  oral casada a parroquia: {orais_casadas} pezas")
    if sen_pa:
        print(f"  con pa que non casa (infórmase, non se forza): {dict(sen_pa)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
