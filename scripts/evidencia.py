"""
Toda afirmación ten unha fonte alcanzable, e compróbase.

Este proxecto leva escrito desde o primeiro día que **unha fonte é sempre
alcanzable desde unha afirmación**. Cumpríase a medias, e a medias non
conta: había unha folla con 36 fontes e 46 pezas que as citan, e ningún dos
dezasete bloques da ficha dun concello dicía cal era a súa. Para saber de
onde saía «1.581 bens catalogados» había que ir a outra pantalla e
adiviñalo.

Un botón que abre un caixón non arranxa iso por si só: arránxao se **cada
bloque declara a súa peza e cada peza resolve a unha fonte de verdade**. Iso
é o que se comproba aquí, e faise lendo o código da tarxeta, non a pantalla:
un bloque que aínda non está en ningunha ficha tamén ten que declarar de
onde vén.

## As tres preguntas

1. **Cada `<Bloque>` declara `peza`?** Un bloque sen peza é unha cifra á que
   non se lle pode preguntar de onde vén.
2. **Esa peza existe en `fontes.json`?** Unha peza inventada é peor ca
   ningunha: o caixón ábrese baleiro e parece que a fonte non existe.
3. **Esa peza resolve a algunha fonte?** Unha peza declarada que apunta a
   unha lista baleira é o mesmo caso.

Sae con 1 e di cal falla.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
from rutas import Datos  # noqa: E402

WEB = Datos()
TARXETA = RAIZ / "apps" / "web" / "components" / "tarxeta.tsx"

# `<Bloque ... titulo="..." ... peza="..." ...>`, e tamén os que non a levan.
BLOQUE = re.compile(r"<Bloque\b[\s\S]{0,700}?/?>")
TITULO = re.compile(r'titulo=\{?"([^"]+)"')
PEZA = re.compile(r'peza="([^"]+)"')
# A segunda peza dun bloque que xunta dúas fontes. «O que se produce aquí»
# di as denominacións (rexistro de DOP e IXP) e o eólico e o viñedo (IDEG):
# se só se comprobase a primeira, a metade do bloque quedaría sen respaldo
# comprobado, que é xusto o que esta porta existe para impedir.
PEZA2 = re.compile(r'peza2="([^"]+)"')
# `peza={b.peza}` non é un descoido: é un bloque que saca a peza da táboa
# `OUTRAS`. Recoñécese, e a táboa compróbase á parte, entrada a entrada.
PEZA_DA_TABOA = re.compile(r"peza=\{[^}]+\}")
FRASES = RAIZ / "apps" / "web" / "lib" / "frases.js"
TABOA = re.compile(r'chave:\s*"([^"]+)"\s*,\s*peza:\s*"([^"]+)"')
TABOA_SEN = re.compile(r'chave:\s*"([^"]+)"\s*,\s*titulo:')


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    folla = json.loads((WEB / "atlas" / "fontes.json").read_text(encoding="utf-8"))
    pezas = folla.get("pezas") or {}
    fontes = {f["id"] for f in folla.get("fontes") or []}

    texto = TARXETA.read_text(encoding="utf-8")
    bloques = BLOQUE.findall(texto)
    sen_peza: list[str] = []
    peza_inventada: list[tuple[str, str]] = []
    peza_baleira: list[tuple[str, str]] = []
    ben = 0

    for b in bloques:
        titulo = (TITULO.search(b) or [None, "(sen título)"])[1]
        m = PEZA.search(b)
        if not m:
            if PEZA_DA_TABOA.search(b):
                # Colle a peza de `OUTRAS`, que se comproba máis abaixo.
                ben += 1
                continue
            sen_peza.append(titulo)
            continue
        # As pezas deste bloque: a súa, e a segunda se xunta dúas fontes.
        m2 = PEZA2.search(b)
        declaradas = [m.group(1)] + ([m2.group(1)] if m2 else [])
        vale = True
        for q in declaradas:
            if q not in pezas:
                peza_inventada.append((titulo, q))
                vale = False
            elif not [i for i in (pezas[q].get("fontes") or []) if i in fontes]:
                peza_baleira.append((titulo, q))
                vale = False
        if vale:
            ben += 1

    print(f"  {len(bloques)} bloques na ficha dun concello")
    print(f"  {ben} declaran unha peza que resolve a unha fonte de verdade")

    # ── E a táboa `OUTRAS`, que xera dez bloques máis ────────────────────
    ftexto = FRASES.read_text(encoding="utf-8")
    da_taboa = dict(TABOA.findall(ftexto))
    sen_na_taboa = [c for c in TABOA_SEN.findall(ftexto)]
    for chave, p in da_taboa.items():
        if p not in pezas:
            peza_inventada.append((f"OUTRAS · {chave}", p))
        elif not [i for i in (pezas[p].get("fontes") or []) if i in fontes]:
            peza_baleira.append((f"OUTRAS · {chave}", p))
    for chave in sen_na_taboa:
        sen_peza.append(f"OUTRAS · {chave}")
    print(f"  {len(da_taboa)} entradas da táboa OUTRAS coa súa peza")

    fallos = len(sen_peza) + len(peza_inventada) + len(peza_baleira)
    if not fallos:
        print(f"\n  ok toda afirmación desta ficha ten fonte alcanzable "
              f"({len(pezas)} pezas · {len(fontes)} fontes)")
        return 0

    if sen_peza:
        print(f"\n  x {len(sen_peza)} bloques non declaran de onde veñen:")
        for t in sen_peza:
            print(f"      {t}")
    if peza_inventada:
        print(f"\n  x {len(peza_inventada)} declaran unha peza que non existe:")
        for t, p in peza_inventada:
            print(f"      {t}  →  «{p}»")
    if peza_baleira:
        print(f"\n  x {len(peza_baleira)} declaran unha peza sen ningunha fonte:")
        for t, p in peza_baleira:
            print(f"      {t}  →  «{p}»")
    print("\n    Unha cifra á que non se lle pode preguntar de onde vén é")
    print("    unha cifra que hai que crer, e este proxecto non pide iso.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
