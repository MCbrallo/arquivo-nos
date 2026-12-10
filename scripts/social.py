"""
Porta: o que se ve cando alguén comparte a ligazón.

## Que se comproba, e por que cada cousa

Isto é a única parte do sitio que se ve **sen entrar**. Nunha lista de
conversas ou nunha liña de tempo, a tarxeta é o sitio enteiro durante os
dous segundos que alguén tarda en decidir se preme. E é tamén a parte que
máis silenciosamente se rompe: non hai pantalla que a amose mentres se
traballa, non hai erro que salte, e o resultado só se ve cando xa está
publicada e alguén cha reenvía.

Por iso:

  · **a imaxe existe e mide o que di medir.** Un `og:image` que apunta a un
    404 non deixa un oco: deixa unha ligazón espida, coma calquera outra.

  · **non pesa de máis.** Non hai un límite documentado, pero por riba do
    mega hai clientes que deixan de amosar a vista previa sen avisar.

  · **as cifras que leva son as de hoxe.** Unha imaxe non se pode ler, así
    que `tarxeta-social.mjs` deixa ao seu carón un `tarxeta.json` co que
    debuxou. Se `cifras.json` mudou e ninguén volveu debuxar, a tarxeta
    segue dicindo o número vello e nada máis o notaría.

  · **as cores que usa son as da casa.** A tarxeta renderízase nun HTML
    solto, sen a folla de estilos da aplicación, así que ten os hexadecimais
    copiados. Unha copia diverxe: aquí compróbase contra `modos.css` e
    `atlas.css`, que son onde viven de verdade.

  · **os metadatos apúntanlle.** Con `metadataBase`, porque sen el o URL
    relativo non se resolve e a tarxeta non chega; e coas medidas, porque
    hai clientes que non descargan a imaxe se non sabe canto ocupa.

  · **o mapa do sitio nomea todas as lentes.** `sitemap.ts` ten a lista
    escrita porque non pode importar o módulo do atlas. Unha lista escrita
    envellece; esta compróbase contra `CATEGORIAS`.

    python scripts/social.py
"""

from __future__ import annotations

import json
import re
import struct
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
WEB = RAIZ / "apps" / "web"
TARXETA = WEB / "public" / "social" / "tarxeta.png"
REXISTRO = WEB / "public" / "social" / "tarxeta.json"
NUCLEO = RAIZ / "packages" / "core"

# Por riba disto hai clientes que non amosan a vista previa. Non está
# documentado en ningures: sábese porque pasa.
TEITO_KB = 900


def png_medidas(ruta: Path) -> tuple[int, int]:
    """O ancho e o alto, da cabeceira IHDR. Sen dependencias: son 8 bytes."""
    cru = ruta.read_bytes()[:33]
    if cru[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("non é un PNG")
    return struct.unpack(">II", cru[16:24])


def cor(ficheiro: Path, nome: str) -> str | None:
    """O valor dun token de cor, tal e como está escrito na súa folla."""
    m = re.search(rf"{re.escape(nome)}\s*:\s*(#[0-9a-fA-F]{{6}})",
                  ficheiro.read_text(encoding="utf-8"))
    return m.group(1).lower() if m else None


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    fallos: list[str] = []

    # ── 1. a imaxe ───────────────────────────────────────────────────────
    if not TARXETA.exists():
        print("  x non hai tarxeta social. Córrese con:")
        print("      node scripts/tarxeta-social.mjs")
        return 1

    ancho, alto = png_medidas(TARXETA)
    kb = TARXETA.stat().st_size // 1024
    rexistro = json.loads(REXISTRO.read_text(encoding="utf-8"))
    escala = rexistro["medidas"]["escala"]
    quere = (rexistro["medidas"]["ancho"] * escala,
             rexistro["medidas"]["alto"] * escala)
    if (ancho, alto) != quere:
        fallos.append(f"a tarxeta mide {ancho}x{alto} e debía medir "
                      f"{quere[0]}x{quere[1]}")
    if kb > TEITO_KB:
        fallos.append(f"a tarxeta pesa {kb} KB, por riba dos {TEITO_KB} que "
                      f"aguantan todos os clientes")
    print(f"  a tarxeta: {ancho}x{alto}, {kb} KB")

    # ── 2. as cifras que leva debuxadas ──────────────────────────────────
    sys.path.insert(0, str(RAIZ / "scripts"))
    from rutas import Datos  # noqa: E402
    hoxe = json.loads((Datos() / "cifras.json").read_text(encoding="utf-8"))
    for chave, valor in rexistro["debuxada_con"].items():
        if hoxe.get(chave) != valor:
            fallos.append(f"a tarxeta di {valor:,} {chave} e hoxe hai "
                          f"{hoxe.get(chave, 0):,}. Volve debuxala: "
                          f"node scripts/tarxeta-social.mjs")

    # ── 3. as cores copiadas ─────────────────────────────────────────────
    mjs = (RAIZ / "scripts" / "tarxeta-social.mjs").read_text(encoding="utf-8")
    copiadas = {m[0]: m[1].lower() for m in
                re.findall(r"^\s*(\w+):\s*\"(#[0-9a-fA-F]{6})\"", mjs, re.M)}
    de_onde = {
        "fondo": (NUCLEO / "modos.css", "--bg"),
        "tinta": (NUCLEO / "modos.css", "--ink"),
        "branda": (NUCLEO / "modos.css", "--ink-soft"),
        "fío": (NUCLEO / "modos.css", "--hair"),
        "verde": (NUCLEO / "modos.css", "--lente-terra-forte"),
        "casa3": (NUCLEO / "paleta-medida.css", "--gal-medido-lousa"),
    }
    for chave, (folla, token) in de_onde.items():
        viva = cor(folla, token)
        if viva is None:
            fallos.append(f"{token} xa non está en {folla.name}")
        elif copiadas.get(chave) != viva:
            fallos.append(f"a tarxeta pinta {chave} de {copiadas.get(chave)} "
                          f"e {token} vale {viva} en {folla.name}")
    print(f"  {len(de_onde)} cores comprobadas contra a súa folla")

    # ── 3 bis. os signos da voz da casa ──────────────────────────────────
    # `glifos.py` comproba isto no TSX, e a tarxeta non é TSX: pasaría sen
    # mirar. A voz da casa ten sesenta e seis signos e non ten maiúsculas;
    # un que non exista debúxase como un cadrado baleiro, que parece un
    # fallo de carga e é un texto sen comprobar.
    from fontTools.ttLib import TTFont  # noqa: E402
    comuns: set[int] | None = None
    for n in (1, 2, 3):
        f = TTFont(WEB / "public" / "tipos" / f"GaliciaFutura-0{n}-Regular.otf")
        seus = {c for t in f["cmap"].tables for c in t.cmap}
        comuns = seus if comuns is None else comuns & seus
    for texto in re.findall(r"casa\(\"([^\"]+)\"\)", mjs):
        faltan = sorted({c for c in texto.lower()
                         if ord(c) not in (comuns or set())})
        if faltan:
            fallos.append(f"a voz da casa non ten {faltan} para «{texto}»")
    print(f"  a voz da casa: {len(comuns or set())} signos nas tres capas")

    # ── 4. os metadatos ──────────────────────────────────────────────────
    disposicion = (WEB / "app" / "layout.tsx").read_text(encoding="utf-8")
    for que, sinal in (
            ("metadataBase", "metadataBase:"),
            ("a ruta da tarxeta", '"/social/tarxeta.png"'),
            ("o ancho e o alto", "width: 1200"),
            ("o texto alternativo", "alt:"),
            ("a tarxeta grande de Twitter", '"summary_large_image"'),
            ("o idioma", '"gl_ES"'),
            ("a canónica", "canonical:")):
        if sinal not in disposicion:
            fallos.append(f"layout.tsx non declara {que}")
    for ruta in ("robots.ts", "sitemap.ts", "lugar/page.tsx",
                 "lugar/[ine]/page.tsx"):
        if not (WEB / "app" / ruta).exists():
            fallos.append(f"falta app/{ruta}")

    # ── 4 bis. as 313 páxinas de lugar ───────────────────────────────────
    #
    # Compróbase o construído, non o código: `.next/server/app/lugar/` ten
    # unha páxina por concello e é o que se vai servir. Se `generateStatic
    # Params` deixase de dar os 313, isto vería 12 e non 313, que é
    # exactamente o tipo de fallo que non se nota ata que xa non se indexa
    # nada.
    saida = WEB / ".next" / "server" / "app" / "lugar"
    if not saida.exists():
        print("  · sen construír: sáltase a comproba das páxinas de lugar")
    else:
        feitas = {q.stem for q in saida.glob("*.html")}
        quere = {e["ine"] for e in
                 json.loads((Datos() / "indice.json").read_text(encoding="utf-8"))
                 if e.get("tipo") == "concello" and e.get("ine")}
        faltan = quere - feitas
        if faltan:
            fallos.append(f"faltan {len(faltan)} páxinas de lugar por xerar "
                          f"(por exemplo {sorted(faltan)[:3]})")
        else:
            print(f"  {len(feitas)} páxinas de lugar xeradas, unha por concello")
        # E que digan algo. Unha páxina que constrúe baleira pasa calquera
        # comproba de existencia.
        for ine in sorted(feitas)[:5]:
            html = (saida / f"{ine}.html").read_text(encoding="utf-8")
            if "<h1>" not in html or "application/ld+json" not in html:
                fallos.append(f"a páxina de {ine} non trae título ou datos "
                              f"estruturados")

    # ── 5. o mapa do sitio contra as lentes de verdade ───────────────────
    atlas = (WEB / "lib" / "atlas.ts").read_text(encoding="utf-8")
    bloque = atlas[atlas.index("CATEGORIAS"):]
    bloque = bloque[:bloque.index("];")]
    vivas = re.findall(r'id:\s*"(\w+)"', bloque)
    mapa = (WEB / "app" / "sitemap.ts").read_text(encoding="utf-8")
    dende = mapa.index("const LENTES")
    listadas = re.findall(r'"(\w+)"', mapa[dende:mapa.index("]", dende)])
    if sorted(vivas) != sorted(listadas):
        fallos.append(f"sitemap.ts nomea {listadas} e as lentes son {vivas}")
    else:
        print(f"  o mapa do sitio nomea as {len(vivas)} lentes")

    if fallos:
        print()
        for f in fallos:
            print(f"  ✗ {f}")
        return 1
    print("\n  ✓ a tarxeta, os metadatos e o mapa do sitio din o que hai")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
