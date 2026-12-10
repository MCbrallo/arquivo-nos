"""
Estampa a marca de ambigüidade nas capas que contan mencións por nome.

Sepárase da colleita a propósito. As tres probas dependen de datos que só
existen despois de ingerir todo —a microtoponimia da RAG e o censo—, así que
un conector non pode decidilo mentres baixa. E ademais isto ten que poder
volver a correrse cando cambie o limiar sen repetir dez horas de rede.

Corre despois de `cobertura.py` no build.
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

from arquivo_nos_ingest.ambiguidade import LECTORES, ler_reconto, marcar   # noqa: E402

def main() -> int:
    idx = {e["ine"]: e["n"]
           for e in json.loads((WEB / "indice.json").read_text(encoding="utf-8"))
           if e["tipo"] == "concello"}

    for nome in LECTORES:
        ruta = WEB / nome
        if not ruta.exists():
            print(f"  {nome}: non existe, sáltase")
            continue
        d = json.loads(ruta.read_text(encoding="utf-8"))
        pc = d.get("por_concello") or {}
        recontos = {k: ler_reconto(nome, v) for k, v in pc.items()}
        marcas = marcar(WEB, idx, recontos)

        postos = 0
        for ine, motivo in marcas.items():
            if ine not in pc:
                continue
            if isinstance(pc[ine], dict):
                pc[ine]["ambiguo"] = motivo
            else:
                # As capas que gardan un número pelado precisan unha caixa
                # aparte: non se lles pode colgar un campo a un enteiro.
                d.setdefault("ambiguos", {})[ine] = motivo
            postos += 1

        d["nota_ambiguidade"] = (
            "Algúns recontos van marcados porque o nome do concello é tamén "
            "outra cousa —unha provincia, unha palabra da paisaxe— ou porque a "
            "cifra non se sostén co tamaño do lugar. Non se descarta o dato: "
            "dise por que vai alto."
        )
        ruta.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")),
                        encoding="utf-8")
        altos = sorted(marcas, key=lambda i: -recontos.get(i, 0))[:3]
        print(f"  {nome}: {postos} marcados  "
              f"({', '.join(idx.get(i, i) for i in altos)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
