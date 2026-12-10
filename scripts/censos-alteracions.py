"""
Porta: un concello co termo mudado ten que dicilo.

## O problema que isto vixía

Vigo multiplicou por vinte e seis a xente que tiña en 1857. Parte foi
crecemento e parte foron dúas anexións: Bouzas en 1904 e Lavadores en 1941.
Na curva os dous chanzos debúxanse igual, e non son o mesmo feito: nun
naceu xente e no outro mudou a raia.

**O dato non se corrixe.** Repartir cara atrás a poboación anexionada sería
inventar unha serie que ninguén publicou. O que se fai é dicilo, e marcar o
ano.

## O que se comproba

  1. **A colleita non perdeu as notas.** O INE publícaas en prosa ao pé da
     mesma páxina da que sae a serie. Se un cambio no analizador as deixase
     de recoller, `censos.json` quedaría sen elas e ninguén o notaría: a
     serie seguiría igual de completa e igual de muda.

  2. **Todas chegan á ficha.** Estar en `censos.json` non abonda: hai que
     estar en `figuras/<ine>.json`, que é o que le a tarxeta. Entre as dúas
     hai un paso que xa se esqueceu doutras cousas.

  3. **Todas din algo.** Unha alteración sen texto é unha marca na curva
     que non se pode ler.

  4. **O ano existe na serie.** Unha nota que fala dun censo que este
     concello non ten sería unha raia debuxada no baleiro.

    python scripts/censos-alteracions.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
from rutas import Datos  # noqa: E402

WEB = Datos()

# O chan. As 48 notas de 39 concellos que hai na colleita do 3 de agosto de
# 2026. Non é un teito que se poida baixar sen máis: se a cifra cae, ou o
# INE mudou a súa páxina ou o analizador deixou de ler algo, e as dúas
# cousas hai que mirarllas á cara.
MINIMO_CONCELLOS = 39
MINIMO_NOTAS = 48


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    censos = json.loads((WEB / "censos.json").read_text(encoding="utf-8"))
    nomes = {e["ine"]: e["n"] for e in
             json.loads((WEB / "indice.json").read_text(encoding="utf-8"))
             if e.get("tipo") == "concello"}

    na_colleita = {i: s["alteracions"] for i, s in censos["series"].items()
                   if s.get("alteracions")}
    notas = sum(len(v) for v in na_colleita.values())
    print(f"  {len(na_colleita)} concellos co termo mudado, {notas} notas do INE")

    fallos: list[str] = []
    if len(na_colleita) < MINIMO_CONCELLOS or notas < MINIMO_NOTAS:
        fallos.append(f"a colleita trae {len(na_colleita)} concellos e {notas} "
                      f"notas, e había {MINIMO_CONCELLOS} e {MINIMO_NOTAS}. "
                      f"Ou mudou a páxina do INE ou o analizador deixou de ler")

    chegan = 0
    for ine, alt in sorted(na_colleita.items()):
        nome = nomes.get(ine, ine)
        ruta = WEB / "figuras" / f"{ine}.json"
        if not ruta.exists():
            fallos.append(f"{nome}: ten alteración e non ten figura")
            continue
        pob = (json.loads(ruta.read_text(encoding="utf-8"))
               .get("poboacion") or {})
        na_ficha = pob.get("alteracions") or []
        if len(na_ficha) != len(alt):
            fallos.append(f"{nome}: {len(alt)} alteracións na colleita e "
                          f"{len(na_ficha)} na ficha")
            continue
        anos_da_serie = {a for a, _ in (pob.get("censos") or [])}
        for x in na_ficha:
            if not (x.get("texto") or "").strip():
                fallos.append(f"{nome}: unha alteración de {x.get('ano')} sen texto")
            # As que fan nacer ou desaparecer o concello poden caer nun ano
            # que esta serie xa non ten, e é correcto: a nota fala de cando
            # apareceu. As demais teñen que caer nun censo que existe.
            elif (x["tipo"] in ("medra", "mingua")
                  and x["ano"] not in anos_da_serie):
                fallos.append(f"{nome}: a nota de {x['ano']} fala dun censo "
                              f"que esta serie non ten")
        chegan += 1

    print(f"  {chegan} chegan á ficha do concello coa súa frase")
    if fallos:
        print()
        for f in fallos[:20]:
            print(f"  ✗ {f}")
        if len(fallos) > 20:
            print(f"      … e {len(fallos) - 20} máis")
        return 1
    print("\n  ✓ todo concello co termo mudado dío na súa curva")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
