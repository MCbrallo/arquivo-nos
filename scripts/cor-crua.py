"""
Ningún compoñente escribe unha cor. Nomea un papel.

Un sistema de tres capas non serve de nada se calquera pode escribir
`#3b98d8` no medio dunha regra. Iso é o que pasou co anterior: había un
ficheiro de fichas de deseño **e cento trinta e tres clases con cores
escritas a man ao lado**, e as dúas cousas convivían sen que ninguén o
notase.

O ficheiro de fichas non se incumpría por maldade: incumpríase porque **non
custaba nada incumprilo**. Isto fai que custe.

## Que se prohibe

Un hexadecimal, un `rgb()` ou un `rgba()` literal no CSS da aplicación ou
nos compoñentes. A cor sae dun papel: `var(--tinta)`, `var(--papel)`.

## Que se admite, e por que

**O ficheiro xerado.** `packages/core/tokens.css` escríbeo `tokens.py` e é
onde viven os valores. Prohibirllo sería prohibir que existan.

**O estilo do mapa.** `estilo.json` son 55 capas de MapLibre e o formato
esixe cores literais; xéraas `estilo-mapa.py` desde a súa escala.

**As cores dun dato.** Unha capa do mapa leva a cor que a identifica e esa
cor está comprobada a ΔE en `cor.mjs`. Van declaradas en `lib/atlas.ts`,
que é o único módulo exento, porque alí a cor **é** o dato.

**O negro e o branco puros** en sombras e veos, que non son cor senón
opacidade.

## O teito, e por que non é cero hoxe

A primeira vez que isto se executou atopou **238 cores escritas a man**, case
todas en `atlas.css`, que é o ficheiro que a refactura vai substituír enteiro.
Poñer a porta en cero hoxe sería bloquear a construción ata rematar R2.

Pero deixala fóra da cadea ata entón tería o efecto contrario: durante toda a
refactura non habería nada que impedise engadir a número 239.

Así que a porta entra hoxe cun **teito que só baixa**. Se o reconto sobe,
falla. Se baixa, baixa o teito soa e dío. Cando chegue a cero, o teito queda
en cero e xa non pode volver subir nunca.

O teito vive en `scripts/cor-crua.teito`, unha liña cun número.

Sae con código 1 e di ficheiro, liña e a cor atopada.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
WEB = RAIZ / "apps" / "web"
TEITO = Path(__file__).with_suffix(".teito")

# Onde se mira.
MIRAR = [WEB / "app", WEB / "components"]

# Onde non, e a razón de cada un está na cabeceira.
EXENTOS = {
    "tokens.css",        # é o ficheiro xerado: alí viven os valores
    "atlas.ts",          # as cores das capas SON o dato, e están medidas
    "figuras.tsx",       # as figuras levan a cor da súa serie
    "cor.mjs", "cores.mjs", "paleta-porta.mjs",
}

# `#000`, `#ffffff`, `rgba(0,0,0,.2)`: non son cor, son opacidade.
NEUTRO_PURO = re.compile(
    r"^(#0{3,8}|#f{3,8}|#FFF{0,5}|rgba?\(\s*0\s*,\s*0\s*,\s*0\s*[,)]|"
    r"rgba?\(\s*255\s*,\s*255\s*,\s*255\s*[,)])", re.I)

COR = re.compile(r"(#[0-9a-fA-F]{3,8}\b|rgba?\([^)]*\))")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    fallos: list[tuple[str, int, str]] = []
    mirados = 0

    for base in MIRAR:
        for f in sorted(base.rglob("*")):
            if f.suffix not in (".css", ".tsx", ".ts") or f.name in EXENTOS:
                continue
            mirados += 1
            try:
                texto = f.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            # Fóra comentarios: alí unha cor é unha explicación, non unha
            # afirmación que alguén vaia ver na pantalla.
            limpo = re.sub(r"/\*[\s\S]*?\*/", lambda m: "\n" * m.group(0).count("\n"), texto)
            limpo = re.sub(r"//[^\n]*", "", limpo)
            for m in COR.finditer(limpo):
                cor = m.group(1)
                if NEUTRO_PURO.match(cor):
                    continue
                liña = limpo[:m.start()].count("\n") + 1
                fallos.append((str(f.relative_to(RAIZ)), liña, cor))

    teito = int(TEITO.read_text(encoding="utf-8").strip()) if TEITO.exists() else 0
    por_ficheiro: dict[str, int] = {}
    for nome, _, _ in fallos:
        por_ficheiro[nome] = por_ficheiro.get(nome, 0) + 1

    print(f"  {mirados} ficheiros de interface mirados")
    if not fallos:
        print("\n  ok ningún compoñente escribe unha cor: todas nomean un papel")
        if teito:
            TEITO.write_text("0\n", encoding="utf-8")
            print("     e o teito queda en cero, de onde xa non pode subir")
        return 0

    print(f"\n  {len(fallos)} cores escritas a man en "
          f"{len(por_ficheiro)} ficheiros (teito {teito}):")
    for nome, n in sorted(por_ficheiro.items(), key=lambda x: -x[1]):
        print(f"      {n:>4}  {nome}")

    if len(fallos) > teito:
        print(f"\n  x subiu de {teito} a {len(fallos)}. As novas:")
        for nome, liña, cor in fallos[-min(8, len(fallos) - teito):]:
            print(f"      {nome}:{liña}  {cor}")
        print("\n    Unha cor que non é un papel é unha cor que ninguén comprobou.")
        print("    Se fai falta unha que non existe, engádese un papel en")
        print("    `scripts/tokens.py`, que a comproba antes de escribila.")
        return 1

    if len(fallos) < teito:
        TEITO.write_text(f"{len(fallos)}\n", encoding="utf-8")
        print(f"\n  ok baixou de {teito} a {len(fallos)}: o teito baixa con ela")
    else:
        print("\n  ok non subiu, e por aquí non pode subir")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
