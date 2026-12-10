"""Ponte: a auditoría das frases está en JavaScript porque as frases o están.

A cadea chama `scripts/<nome>.py`, e as frases viven en
`apps/web/lib/frases.js` para que as poidan usar tanto a interface como o
auditor. Este ficheiro só é o paso dun ao outro.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
WEB = RAIZ / "apps" / "web"


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    r = subprocess.run(
        ["node", "scripts/frases-auditoria.mjs"],
        cwd=WEB, capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    saida = [l for l in (r.stdout or "").splitlines()
             if "MODULE_TYPELESS" not in l and "Reparsing" not in l
             and "To eliminate" not in l and "trace-warnings" not in l]
    print("\n".join(saida).rstrip())
    if r.returncode and (r.stderr or "").strip():
        print((r.stderr or "").strip()[:600])
    return r.returncode


if __name__ == "__main__":
    raise SystemExit(main())
