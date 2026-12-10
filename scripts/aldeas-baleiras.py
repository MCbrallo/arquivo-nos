"""
As aldeas que quedaron baleiras.

Galicia ten **máis da metade das aldeas deshabitadas de España**. Non é unha
metáfora nin un titular: é o que di o nomenclátor, e estaba no dato deste
proxecto desde que se colleitaron as entidades de poboación, sen que ninguén
o contase.

## O cero que non é cero

Das 36.190 entidades que ten o mapa, **7.875 non teñen ficha no
nomenclátor**: son lugares e puntos que a cartografía coñece e que o INE non
conta por separado. O servizo devólvelles poboación cero.

Contándoos, Galicia tería **9.768 aldeas baleiras**. Sen contalos son
**1.829**, que é o que cadra co que publica o IGE. A diferenza son oito mil
afirmacións que non se poden facer, e é o tipo de erro que un titular non
perdoa: «Galicia ten dez mil aldeas baleiras» sería falso e soaría ben.

Aquí só se conta o que ten ficha e, polo tanto, reconto.

## O que aínda non se pode dicir

**En que ano quedou baleira cada unha.** Iso é o dato que de verdade
importa, porque unha aldea que se baleirou en 1975 e outra que se baleirou o
ano pasado non contan a mesma historia. Precisa a serie do nomenclátor ano a
ano, e o que temos é unha foto de 2024, así que non se estima aquí.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
from rutas import Datos  # noqa: E402

WEB = Datos()
ANO = 2024


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    idx = json.loads((WEB / "indice.json").read_text(encoding="utf-8"))
    nomes = {e["ine"]: e["n"] for e in idx if e.get("tipo") == "concello"}

    por_concello: dict[str, dict] = {}
    tot_con_ficha = tot_baleiras = tot_dun = tot_sen_ficha = 0

    for ine in sorted(nomes):
        f = WEB / f"entidades/{ine}.geojson"
        if not f.exists():
            continue
        d = json.loads(f.read_text(encoding="utf-8"))
        baleiras: list[str] = []
        dun: list[str] = []
        con_ficha = sen_ficha = 0
        for ft in d.get("features", []):
            p = ft.get("properties") or {}
            # Dúas maneiras de saber que esta entidade non ten reconto: que
            # o campo veña baleiro (como o escribe o conector desde agosto de
            # 2026) ou que o seu identificador diga que non está no
            # nomenclátor, que é o que hai no dato xa colleitado. Váleme
            # calquera das dúas, e así isto funciona sen recolleitar.
            fóra = (p.get("uri") or "").rsplit(":", 1)[-1] == "no"
            if p.get("p24") is None or fóra:
                sen_ficha += 1
                continue
            con_ficha += 1
            if p["p24"] == 0:
                baleiras.append(p.get("n") or "(sen nome)")
            elif p["p24"] == 1:
                dun.append(p.get("n") or "(sen nome)")
        if not con_ficha:
            continue
        tot_con_ficha += con_ficha
        tot_sen_ficha += sen_ficha
        tot_baleiras += len(baleiras)
        tot_dun += len(dun)
        if baleiras or dun:
            por_concello[ine] = {
                "n": len(baleiras),
                "dun": len(dun),
                "de": con_ficha,
                # Os nomes, ordenados, porque un reconto sen nomes non se
                # pode comprobar e ademais non emociona a ninguén. Unha
                # aldea baleira ten nome, e ese nome é o que queda dela.
                "nomes": sorted(baleiras),
                "nomes_dun": sorted(dun),
            }

    saida = {
        "actualizado": f"{ANO}",
        "fonte": "Nomenclátor de entidades de poboación (IDEG, sobre INE)",
        "ano": ANO,
        "nota": (
            f"Entidades cunha soa persoa ou ningunha, a 1 de xaneiro de "
            f"{ANO}. Só se contan as {tot_con_ficha:,} que teñen ficha no "
            f"nomenclátor: as outras {tot_sen_ficha:,} son lugares que a "
            f"cartografía coñece e que o INE non conta por separado, e o "
            f"servizo devólvelles cero. Un cero que quere dicir «ninguén o "
            f"contou» non é unha aldea baleira."),
        "total": {"baleiras": tot_baleiras, "dun": tot_dun,
                  "con_ficha": tot_con_ficha, "sen_ficha": tot_sen_ficha},
        "por_concello": por_concello,
    }
    ruta = WEB / "aldeas-baleiras.json"
    ruta.write_text(json.dumps(saida, ensure_ascii=False, separators=(",", ":")),
                    encoding="utf-8")

    peor = sorted(por_concello.items(), key=lambda x: -x[1]["n"])[:8]
    print(f"  {tot_baleiras:,} entidades con cero habitantes en {ANO}, "
          f"e {tot_dun:,} cunha soa persoa")
    print(f"  contadas sobre as {tot_con_ficha:,} que teñen ficha; "
          f"as {tot_sen_ficha:,} sen ficha non se contan")
    print(f"  {len(por_concello)} concellos teñen algunha")
    print()
    for ine, v in peor:
        print(f"     {nomes.get(ine, ine):<26} {v['n']:>4} baleiras "
              f"de {v['de']:>4} entidades")
    print(f"\n  ✓ aldeas-baleiras.json  ({ruta.stat().st_size // 1024} kB)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
