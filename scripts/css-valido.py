"""
Que o CSS xerado sexa CSS.

Isto naceu dun fallo que non se viu mirando o ficheiro. `modos.py` escribiu
as sete cores das lentes **fóra de calquera bloque**:

    /* As cores das lentes */
      --lente-terra: #6d8154;
      ...
      --lente-xente: #507898;

    .cristal { background: var(--glass); ... }

En CSS iso non é unha declaración que se ignore. É o **principio dun
selector**: o analizador consome ata a primeira chave, así que a regra
seguinte pasou a chamarse `--lente-xente:#507898;.cristal` e deixou de casar
con nada.

O resultado foi que o cristal desapareceu da pantalla enteira. E o difícil
foi atopalo: `grep` seguía dando `.cristal{...}` no ficheiro servido, porque
o texto estaba alí. O que non estaba era o selector.

Así que non chega con que o ficheiro exista e conteña o que se busca.

## Que se comproba

**Que non hai declaracións soltas** fóra dun bloque. É o fallo de arriba.

**Que as chaves casan.** Unha de máis ou de menos e o resto do ficheiro
queda dentro doutra regra.

**Que cada `var(--x)` que se usa está definido nalgures.** Un `var()` sen
valor nin reserva non é un erro visible: a propiedade queda sen aplicar e o
elemento queda transparente, que é exactamente o que pasou con `--accent`.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]

# Os xerados, que son os que ninguén revisa a man.
XERADOS = sorted((RAIZ / "packages" / "core").glob("*.css"))
# E os escritos, porque o mesmo erro pódese cometer a man.
# `rglob` e non `glob`: as follas das rutas novas viven nunha carpeta
# propia (`app/lugar/lugar.css`) e un `glob` de primeiro nivel non as
# vía. Unha porta que non mira un ficheiro é peor ca non tela: a folla
# de `lugar` prometía no seu propio comentario que esta porta a
# comprobaba, e non era certo.
ESCRITOS = sorted((RAIZ / "apps" / "web" / "app").rglob("*.css"))

COMENTARIO = re.compile(r"/\*[\s\S]*?\*/")
DECLARA = re.compile(r"^\s*(--)?[a-zA-Z-]+\s*:")


def mirar(ruta: Path) -> list[str]:
    texto = COMENTARIO.sub(lambda m: "\n" * m.group(0).count("\n"),
                           ruta.read_text(encoding="utf-8"))
    fallos: list[str] = []

    fondo = 0
    for n, liña in enumerate(texto.splitlines(), 1):
        limpa = liña.strip()
        if not limpa:
            continue
        # Unha declaración a fondo cero é o fallo que motivou isto.
        #
        # Pero un selector tamén pode levar dous puntos, e daquela
        # `DECLARA` casa con el: `a:hover { ... }` ou
        # `html:has(.lugar) { ... }` líanse como declaracións soltas. Por
        # iso se descartan as liñas que abren bloque e as que rematan en
        # coma, que son a primeira liña dun selector de varias. O fallo
        # orixinal, un `color: red;` solto, non fai nin unha cousa nin a
        # outra e séguese collendo.
        if (fondo == 0 and DECLARA.match(limpa) and not limpa.startswith("@")
                and "{" not in limpa and not limpa.endswith(",")):
            fallos.append(f"{ruta.name}:{n}  declaración fóra de bloque: "
                          f"{limpa[:52]}")
        fondo += limpa.count("{") - limpa.count("}")
        if fondo < 0:
            fallos.append(f"{ruta.name}:{n}  unha chave de peche de máis")
            fondo = 0
    if fondo:
        fallos.append(f"{ruta.name}  quedan {fondo} bloques sen pechar")
    return fallos


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ficheiros = [f for f in XERADOS + ESCRITOS if f.exists()]
    fallos: list[str] = []
    for f in ficheiros:
        fallos += mirar(f)

    # ── As variables que se usan e non existen ───────────────────────────
    #
    # Búscanse en todo o CSS xunto, porque unha pode definirse nun ficheiro
    # e usarse noutro, que é o normal.
    todo = "\n".join(COMENTARIO.sub("", f.read_text(encoding="utf-8"))
                     for f in ficheiros)
    definidas = set(re.findall(r"(--[a-zA-Z0-9-]+)\s*:", todo))
    # `var(--x, algo)` leva reserva: se falta, non queda transparente.
    usadas = set(re.findall(r"var\(\s*(--[a-zA-Z0-9-]+)\s*\)", todo))
    # As que pon next/font en tempo de execución non están en ningún CSS.
    fóra = {v for v in usadas - definidas if not v.startswith("--tipo-")}
    for v in sorted(fóra):
        fallos.append(f"{v} úsase e non se define en ningún CSS")

    print(f"  {len(ficheiros)} follas · {len(definidas)} variables definidas · "
          f"{len(usadas)} usadas sen reserva")
    if fallos:
        print(f"\n  x {len(fallos)}:")
        for f in fallos[:20]:
            print(f"      {f}")
        print("\n    Unha declaración fóra de bloque non se ignora: cómelle o")
        print("    selector á regra seguinte, e esa regra deixa de existir sen")
        print("    que nada o diga. `grep` segue atopándoa no ficheiro.")
        return 1
    print("\n  ok todo o CSS é CSS, e ningún var() apunta ao baleiro")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
