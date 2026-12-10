"""
Volve analizar os censos do bronce, sen baixar nada.

Para isto existe o bronce. As 313 páxinas do INE están gardadas tal e como
chegaron, así que cando se arranxa o analizador non hai por que volver
molestar ao servidor do INE nin agardar os minutos de pausa entre peticións:
léese o que xa está e reescríbese o derivado.

Fixo falla o 1 de agosto de 2026, cando se descubriu que o analizador
corría a serie enteira nos concellos que tiveron unha alteración municipal
(ver ADR-0089). Trece concellos publicaban a poboación equivocada, entre
eles A Coruña, Santiago e Ourense.

    python scripts/censos-reanalizar.py
"""

from __future__ import annotations

import json
import sys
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


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    from arquivo_nos_ingest.censos import ALIAS_INE, _compoñer, parsear

    bronces = sorted((RAIZ / "data" / "bronze" / "ine-censos-1842").glob("*/"))
    if not bronces:
        print("  ✗ non hai bronce de censos: hai que colleitar primeiro")
        return 1
    d = bronces[-1]

    anterior = {}
    ruta = WEB / "censos.json"
    if ruta.exists():
        anterior = json.loads(ruta.read_text(encoding="utf-8"))

    series: dict[str, dict] = {}
    propias: dict[str, dict] = {}
    fallos: list[str] = []
    fusionados = set(ALIAS_INE.values())
    for f in sorted(d.glob("*.html")):
        ine = f.stem
        # Un fusionado publica UN censo, o de 2021, e a rede que rexeita
        # páxinas rotas tomábao por unha. A el pídeselle cun.
        doc = parsear(f.read_text(encoding="utf-8", errors="replace"), ine,
                      minimo_anos=1 if ine in fusionados else 10)
        if doc is None:
            if ine not in fusionados:
                fallos.append(ine)
        elif ine in fusionados:
            propias[ine] = doc
        else:
            series[ine] = doc

    # A mesma composición que fai a colleita: os extintos súmanse no vivo que
    # os herdou e retíranse, e enriba vai o que o INE publica do propio vivo.
    _compoñer(series, propias)

    cambiados = []
    vellas = anterior.get("series", {})
    for ine, doc in series.items():
        v = vellas.get(ine)
        if v and (v.get("anos") != doc["anos"] or v.get("dereito") != doc["dereito"]):
            cambiados.append(ine)

    saida = dict(anterior)
    saida["series"] = series
    ruta.write_text(json.dumps(saida, ensure_ascii=False), encoding="utf-8")

    nomes = {e["ine"]: e["n"] for e in
             json.loads((WEB / "indice.json").read_text(encoding="utf-8"))
             if e.get("tipo") == "concello"}
    print(f"  {len(series)} concellos reanalizados desde {d.name}")
    if fallos:
        print(f"  ⚠ {len(fallos)} sen táboa: {fallos[:8]}")
    if cambiados:
        print(f"  {len(cambiados)} series cambiaron:")
        for ine in cambiados[:15]:
            v, n = vellas[ine], series[ine]
            ult_v = next((x for x in reversed(v["dereito"]) if x), "?")
            ult_n = next((x for x in reversed(n["dereito"]) if x), "?")
            print(f"      {nomes.get(ine, ine):<26} último censo: {ult_v:,} → {ult_n:,}")
    else:
        print("  ningunha serie cambia: o analizador daba o mesmo")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
