"""
Recalcula a densidade documental por concello (coroplético da lente MEMORIA).

Este ficheiro servíase sen ter quen o xerase: creárase a man nunha sesión
anterior. Consecuencia inmediata: a segunda colleita de Hispana levou o fondo
dixital de 20 concellos a 207 e o mapa seguiu pintando os 20, porque ninguén
volvía escribir o ficheiro. Un derivado sen orde que o reproduza envellece en
silencio, que é a peor maneira de envellecer.

A densidade son dúas cousas sumadas, e as dúas se gardan por separado para
que a ficha poida dicir de onde vén cada unha:
  gaz — mencións na Gazeta de Madrid (1661-1959), nomes históricos incluídos
  dix — pezas do fondo dixital cosechado (Galiciana + prensa histórica)

**Non mide importancia histórica.** Mide canto se escribiu cun nome. Un
concello que se chama coma unha palabra común aparece máis, e a lenda do
mapa dío. Por iso o campo chámase densidade DOCUMENTAL.

    python scripts/memoria-densidade.py
"""

from __future__ import annotations

import datetime as dt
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


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")

    gazeta = json.loads((WEB / "gazeta.json").read_text(encoding="utf-8"))["por_concello"]
    resumo = json.loads((WEB / "memoria-resumo.json").read_text(encoding="utf-8"))
    dixital = resumo["por_concello"]

    inases = {
        f["properties"]["ine"]
        for f in json.loads((WEB / "concellos.geojson").read_text(encoding="utf-8"))["features"]
    }

    por_concello = {}
    for ine in sorted(inases):
        # n_hist inclúe as formas históricas do nome (Arteijo, Finisterre…):
        # son o mesmo lugar e o mesmo rastro documental.
        g = gazeta.get(ine, {})
        gaz = int(g.get("n_hist") or g.get("n", 0) or 0)
        dix = int(dixital.get(ine, 0) or 0)
        por_concello[ine] = {"gaz": gaz, "dix": dix, "total": gaz + dix}

    antes = {}
    ruta = WEB / "memoria-densidade.json"
    if ruta.exists():
        antes = json.loads(ruta.read_text(encoding="utf-8")).get("por_concello", {})

    ruta.write_text(json.dumps({
        "actualizado": dt.date.today().isoformat(),
        "nota": "Mencións na Gazeta de Madrid (1661-1959, incluídos os nomes "
                "históricos) máis pezas do fondo dixital cosechado. É densidade "
                "DOCUMENTAL, non importancia histórica: un concello cun nome "
                "común aparece máis.",
        "fontes": [
            "Gazeta de Madrid · Axencia Estatal BOE",
            resumo["fonte"],
        ],
        "por_concello": por_concello,
    }, ensure_ascii=False), encoding="utf-8")

    con_dix = sum(1 for v in por_concello.values() if v["dix"])
    con_dix_antes = sum(
        1 for v in antes.values()
        if (v.get("dix") or (v.get("total", 0) - v.get("gaz", 0))) > 0
    )
    print(f"  concellos: {len(por_concello)}")
    print(f"  con fondo dixital: {con_dix}  (eran {con_dix_antes})")
    print(f"  mencións na Gazeta: {sum(v['gaz'] for v in por_concello.values()):,}")
    print(f"  pezas do fondo dixital: {sum(v['dix'] for v in por_concello.values()):,}")

    idx = {
        e["ine"]: e["n"]
        for e in json.loads((WEB / "indice.json").read_text(encoding="utf-8"))
        if e["tipo"] == "concello"
    }
    top = sorted(por_concello.items(), key=lambda x: -x[1]["total"])[:6]
    print("  máis documentados:")
    for ine, v in top:
        print(f"    {idx.get(ine, ine):26} {v['total']:>7,}  "
              f"({v['gaz']:,} Gazeta · {v['dix']:,} fondo dixital)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
