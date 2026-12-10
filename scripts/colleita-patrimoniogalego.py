"""
Deixa a colleita de Patrimonio Galego traballando soa.

Son 13.844 fichas a dez segundos cada unha, que é o que pide o seu
robots.txt: unhas 39 horas. Por iso non se lanza dentro dunha sesión, senón
como proceso á parte que escribe nun rexistro.

    python scripts/colleita-patrimoniogalego.py

Pódese cortar cando se queira e volver lanzar: retómase onde quedou, porque
cada ficha se escribe no acto. Se se corta a rede, os fallos anótanse ficha a
ficha e a colleita continúa; unha segunda pasada recolle os que fallaran.
"""

from __future__ import annotations

import sys
import traceback
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "packages" / "ingest"))

from arquivo_nos_ingest.patrimoniogalego import ingerir_patrimoniogalego  # noqa: E402


def main() -> int:
    try:
        m = ingerir_patrimoniogalego(RAIZ)
    except Exception:
        traceback.print_exc()
        return 1
    print(f"\nrematado: {m['fichas']:,} fichas de {m['no_indice']:,} "
          f"({m['erros']} erros)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
