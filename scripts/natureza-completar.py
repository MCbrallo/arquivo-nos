"""
Remata a colleita de GBIF reintentando o que fallou.

A primeira pasada deixou 261 dos 313 concellos: os outros 52 caeron de golpe
e todos xuntos ao final, que é a sinal típica de límite de peticións por
minuto, non de datos que non existan. Como o conector é reanudable, cada
reintento só pide o que falta.

Espérase entre roldas: reintentar de contado contra un servizo que acaba de
dicir «abonda» é maleducado e ademais non funciona.

    python scripts/natureza-completar.py
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "packages" / "ingest"))

from arquivo_nos_ingest.natureza import ingerir_natureza  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    manifesto = None
    for rolda in range(1, 5):
        manifesto = ingerir_natureza(RAIZ)
        feitos, fallos = manifesto["concellos"], manifesto["fallos"]
        print(f"  rolda {rolda}: {feitos}/313 concellos · {len(fallos)} fallos")
        if not fallos:
            break
        espera = 30 * rolda
        print(f"    agardando {espera}s antes de reintentar…", flush=True)
        time.sleep(espera)

    print(f"\n  observacións agregadas: {manifesto['observacions']:,}")
    print(f"  especies resoltas: {manifesto['especies_resoltas']}")
    if manifesto["fallos"]:
        print(f"  seguen sen colleitar ({len(manifesto['fallos'])}): "
              f"{', '.join(manifesto['fallos'][:8])}…")
        print("  → quedan marcados como 'sen_colleitar' na ficha, non como baleiros")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
