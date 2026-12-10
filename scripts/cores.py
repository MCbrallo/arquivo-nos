"""Ponte: a porta do cores está en JavaScript porque o texto o está.

Igual que `frases-auditoria.py`. A cadea chama `scripts/<nome>.py`, e as
paletas que se miden viven en `lib/atlas.ts`.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
WEB = RAIZ / "apps" / "web"

RUIDO = ("MODULE_TYPELESS", "Reparsing", "To eliminate", "trace-warnings")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    r = subprocess.run(
        ["node", "scripts/cores.mjs"],
        cwd=WEB, capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    saida = [l for l in (r.stdout or "").splitlines()
             if not any(x in l for x in RUIDO)]
    print("\n".join(saida).rstrip())
    if r.returncode and (r.stderr or "").strip():
        print((r.stderr or "").strip()[:600])
    return r.returncode


if __name__ == "__main__":
    raise SystemExit(main())
