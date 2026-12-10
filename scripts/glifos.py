"""
Ningunha letra que se amose pode faltar na tipografía que a debuxa.

A voz da casa, Galicia Futura, ten **sesenta e seis signos**. Ten as
minúsculas da `a` á `z`, as cifras, os acentos galegos completos e pouco
máis. **Non ten maiúsculas.** Non ten paréntese, nin comiña, nin barra, nin
comiñas latinas, nin porcentaxe.

Cando un tipo non ten un signo, o navegador non avisa: debuxa un cadrado
baleiro, ou colle a letra doutra tipografía calquera e mestura dous debuxos
na mesma palabra. As dúas cousas parecen un fallo de carga e non o son: son
un texto que ninguén comprobou.

O compoñente `Casa` xa arranxa o único que se pode arranxar sen mudar o que
di a frase, que é pasala a minúscula. O resto ten que mirarse aquí, porque
cambiar un `(` por outra cousa **si** muda o que di.

**Compróbase:** todo texto literal que pase por `<Casa>` ten que existir
enteiro no cmap dos tres ficheiros. Non nun deles: nos tres, porque as tres
capas debuxan a mesma palabra e se unha non ten o signo, esa capa deixa un
oco e as outras dúas quedan á vista soas.

Sae con código 1 se algún signo falta.
"""

from __future__ import annotations

import re
import sys
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
TIPOS = RAIZ / "apps" / "web" / "public" / "tipos"
COMPS = RAIZ / "apps" / "web" / "components"

FICHEIROS = ("GaliciaFutura-01-Regular.otf",
             "GaliciaFutura-02-Regular.otf",
             "GaliciaFutura-03-Regular.otf")

# `<Casa ...>texto</Casa>`, co texto todo nunha liña. Se algún día se
# escribe en varias, esta expresión deixa de velo: por iso a porta di
# cantos atopou, para que se note se o número baixa sen motivo.
CASA = re.compile(r"<Casa\b[^>]*>([^<{]+)</Casa>")


def nome_do_signo(c: str) -> str:
    try:
        return unicodedata.name(c)
    except ValueError:
        return f"U+{ord(c):04X}"


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        from fontTools.ttLib import TTFont
    except ImportError:
        print("  ✗ falta fontTools (pip install fonttools)")
        return 1

    comun: set[int] | None = None
    for f in FICHEIROS:
        ruta = TIPOS / f
        if not ruta.exists():
            print(f"  ✗ falta {ruta}")
            return 1
        cm = set(TTFont(ruta).getBestCmap() or {})
        comun = cm if comun is None else (comun & cm)
    assert comun is not None

    textos: list[tuple[str, int, str]] = []
    for f in sorted(COMPS.glob("*.tsx")):
        fonte = f.read_text(encoding="utf-8")
        for m in CASA.finditer(fonte):
            liña = fonte[:m.start()].count("\n") + 1
            textos.append((f.name, liña, m.group(1).strip()))

    fallos: list[str] = []
    for nome, liña, cru in textos:
        # O compoñente pasa a minúscula antes de debuxar, así que é iso o
        # que hai que comprobar e non o que está escrito no código.
        for c in set(cru.lower()):
            if ord(c) not in comun:
                fallos.append(
                    f"{nome}:{liña} «{cru}» leva «{c}» ({nome_do_signo(c)}) "
                    f"e Galicia Futura non o ten")

    print(f"  {len(textos)} textos na voz da casa · {len(comun)} signos "
          f"comúns ás tres capas")
    if fallos:
        print(f"\n  ✗ {len(fallos)} signos que se debuxarían como un cadrado:")
        for x in sorted(set(fallos)):
            print(f"      {x}")
        return 1
    print("\n  ✓ todo o que se amosa na voz da casa existe nas tres capas")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
