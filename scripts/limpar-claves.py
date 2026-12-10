"""
Sacar a clave de Europeana de todo o que xa a ten dentro.

Europeana devolve a ligazón de cada peza rematada en
`?utm_source=api&utm_medium=api&utm_campaign=<a-túa-clave>`. Gardábase tal
cal, así que **a credencial acabou no dato servido ao navegador e nunha
maqueta versionada no repositorio**.

Ninguén a puxo alí a man. Chegou pegada a un campo que parecía inocente, que
é exactamente como se filtran as claves: non por descoido ao escribilas,
senón por copialas sen mirar dentro dun valor que viña de fóra.

`europeana.py` xa non as garda desde a corrección do 3 de agosto de 2026.
Isto limpa o que quedou escrito antes, sen ter que volver colleitar: os
parámetros `utm_` son medición de tráfico e quitalos non cambia a onde leva
a ligazón.

Corre unha vez. Se non atopa nada, dío e sae en cero.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]

# Onde mirar. Non se percorre o repositorio enteiro para non tocar
# `node_modules` nin o bronce, que é inmutable por decisión e non se toca
# nin para isto: se a clave está no bronce, está na resposta orixinal do
# servidor e ese ficheiro é a proba de que se pediu así.
ONDE = [
    RAIZ / "apps" / "web" / "public" / "datos",
    RAIZ / "data" / "silver",
    RAIZ / "maquetas",
]
EXTENSIONS = {".json", ".geojson", ".html", ".ts", ".tsx", ".js", ".md"}

# Un parámetro `utm_*` dentro dun URL, co seu separador.
UTM = re.compile(r"[?&]utm_(?:source|medium|campaign|term|content)=[^&\"'\s\\]*")


def limpar(texto: str) -> tuple[str, int]:
    """Quita os `utm_` e deixa o URL ben formado.

    Hai que arranxar o separador despois de cortar: se se quita o primeiro
    parámetro queda `base&resto`, que non é un URL válido.
    """
    novo, n = UTM.subn("", texto)
    if n:
        novo = re.sub(r"\?&", "?", novo)
        novo = re.sub(r"(https?://[^\s\"'\\]*?)&(?=[\w-]+=)(?![^\s\"'\\]*\?)",
                      r"\1?", novo)
    return novo, n


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    tocados: list[tuple[str, int]] = []
    total = 0

    for base in ONDE:
        if not base.exists():
            continue
        for f in sorted(base.rglob("*")):
            if not f.is_file() or f.suffix not in EXTENSIONS:
                continue
            try:
                texto = f.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            if "utm_" not in texto:
                continue
            novo, n = limpar(texto)
            if not n:
                continue
            f.write_text(novo, encoding="utf-8")
            tocados.append((str(f.relative_to(RAIZ)), n))
            total += n

    if not tocados:
        print("  ningunha ligazón leva parámetros de seguimento")
        return 0

    tocados.sort(key=lambda x: -x[1])
    print(f"  {total:,} ligazóns limpas en {len(tocados)} ficheiros")
    for nome, n in tocados[:10]:
        print(f"     {n:>6,}  {nome}")
    if len(tocados) > 10:
        print(f"     e {len(tocados) - 10} ficheiros máis")
    print("\n  ✓ a clave xa non está en ningunha ligazón gardada")
    print("  ⚠ pero estivo publicada: hai que rotala en pro.europeana.eu")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
