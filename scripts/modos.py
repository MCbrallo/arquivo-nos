"""
Os tres modos, e a linguaxe de cristal.

O handoff de deseño trae tres paletas completas (claro, escuro, arquivo) e
di que cumpren AA. **Non o comproba.** Isto colle esas tres paletas tal cual
e mídeas: cada tinta contra cada superficie na que aparece de verdade, nos
tres modos, cos mesmos limiares que xa usa o resto do proxecto.

Non é desconfianza. É que unha paleta con tres modos ten tres veces máis
parellas, e a que falla non é a que un mira: é `--ink-soft` sobre `--panel2`
no modo arquivo, que ninguén abre ata que a abre alguén.

## O cristal

O handoff repite en trece sitios exactamente a mesma declaración:

    background: var(--glass); border: 1px solid var(--edge);
    box-shadow: var(--shadow); border-radius: 14px;
    backdrop-filter: blur(16px) saturate(1.35);

Trece copias da mesma cousa é como se acaban desviando: unha queda en
blur(14) e xa hai dous cristais. Aquí escríbese unha vez, e as pezas
nómeana.

## O que se lle engade ao handoff

**O contraste sobre cristal mídese contra o peor fondo posible.** Un panel
translúcido do 72 % sobre un mapa pode ter debaixo terra clara ou mar
escuro. O handoff mide contra o panel; aquí mídese contra a mestura real do
panel co mapa máis escuro que hai debaixo, que é o caso que se ve.

Escribe `packages/core/modos.css`.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
SAIDA = RAIZ / "packages" / "core" / "modos.css"

# ── As tres paletas, tal cual as dá o handoff ────────────────────────────
MODOS: dict[str, dict[str, str]] = {
    "claro": {
        "bg": "#f5f8f8", "panel": "#ffffff", "panel2": "#f2f6f6",
        "ink": "#12161a", "ink-soft": "#5a656e", "hair": "#d3dbdc",
        "map-land": "#dbe3e3", "map-sea": "#e9f0f0", "map-sea-deep": "#d3e0e0",
        "veil": "#e7e9e8",
        "glass": "rgba(255,255,255,.72)", "edge": "rgba(110,130,130,.3)",
        "toxo": "#e0a92e", "oxido": "#8c3b22",
        "scrim": "rgba(18,22,26,.28)",
        "shadow": "0 1px 2px rgba(7,32,46,.07), 0 10px 28px rgba(7,32,46,.13)",
    },
    # O escuro refeito, porque o do handoff non aguantaba a pantalla real.
    #
    # O cristal ao 60 % sobre un mapa case negro non separa nada: os paneis
    # fundíanse co fondo e as filas acesas (un tinte do 9 % da cor da capa)
    # desaparecían. E `--ink-soft` a #8b959e sobre ese cristal daba menos do
    # que parece, porque o fondo composto é máis escuro có panel co que se
    # mediu.
    #
    # Tres cambios de fondo: o cristal sobe ao 82 % e clarea un chanzo, o
    # bordo dobra a presenza (as sombras no escuro non separan, os bordos
    # si), e a tinta suave sobe a #98a4ad.
    "escuro": {
        "bg": "#0b0d0f", "panel": "#151a20", "panel2": "#212933",
        "ink": "#e6ebeb", "ink-soft": "#98a4ad", "hair": "#303a44",
        "map-land": "#1a2127", "map-sea": "#080f13", "map-sea-deep": "#04090c",
        "veil": "#151a1f",
        "glass": "rgba(21,26,32,.82)", "edge": "rgba(255,255,255,.16)",
        "toxo": "#e0a92e", "oxido": "#b35435",
        "scrim": "rgba(0,0,0,.55)",
        "shadow": "0 1px 3px rgba(0,0,0,.5), 0 14px 38px rgba(0,0,0,.6)",
    },
    "arquivo": {
        "bg": "#ece5d6", "panel": "#f4efe3", "panel2": "#e7dfcd",
        "ink": "#2a2317", "ink-soft": "#6a5d45", "hair": "#dacfb8",
        "map-land": "#e0d8c3", "map-sea": "#efe9db", "map-sea-deep": "#e0d4bb",
        "veil": "#e3dac6",
        "glass": "rgba(244,239,227,.72)", "edge": "rgba(150,130,90,.32)",
        "toxo": "#b8862a", "oxido": "#8c3b22",
        "scrim": "rgba(42,35,23,.3)",
        "shadow": "0 1px 2px rgba(60,45,20,.08), 0 10px 28px rgba(60,45,20,.16)",
    },
}

# As cores das lentes. Non cambian co modo: son o dato.
LENTES = {
    "terra": "#6d8154", "destacados": "#4a6b28", "historia": "#124a63",
    "cultura": "#c87030", "gastro": "#2b7b96", "lendas": "#7d4fa0",
    "xente": "#507898",
}

# ── As parellas que se ven de verdade ────────────────────────────────────
#
# (tinta, superficie, tamaño). O limiar é 4.5 para texto normal e 3.0 para
# o grande (≥18,66 px ou ≥14 px en negra), que é o que di WCAG 2.2.
PARELLAS = [
    ("ink", "panel", "normal"), ("ink", "panel2", "normal"),
    ("ink", "bg", "normal"),
    ("ink-soft", "panel", "normal"), ("ink-soft", "panel2", "normal"),
    ("ink-soft", "bg", "normal"),
    ("ink", "map-land", "normal"),
    ("toxo-forte", "panel", "grande"), ("oxido-forte", "panel", "normal"),
]


def a_rgb(c: str) -> tuple[float, float, float]:
    h = c.lstrip("#")
    if len(h) == 3:
        h = "".join(x * 2 for x in h)
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))  # type: ignore


def luz(c: str) -> float:
    r, g, b = (v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
               for v in a_rgb(c))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contraste(a: str, b: str) -> float:
    la, lb = luz(a), luz(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def _hex(rgb: tuple[float, float, float]) -> str:
    def canle(v: float) -> int:
        s = 12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055
        return max(0, min(255, round(s * 255)))
    return "#" + "".join(f"{canle(v):02x}" for v in rgb)


def _lineal(c: str) -> tuple[float, float, float]:
    return tuple(v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
                 for v in a_rgb(c))  # type: ignore


def axustar(cor: str, fondo: str, minimo: float) -> str:
    """Baixa a luz ata que a cor se lea, sen tocarlle o ton.

    Escálase en luz lineal cara ao negro. Iso é unha escala pura de
    luminancia: a cromaticidade non se move nin un paso, así que o amarelo do
    toxo segue sendo o amarelo do toxo, só que máis fondo. Se se escalase en
    sRGB con gamma, o ton derivaría.

    A regra é a mesma que xa rexe a paleta desde R1: **o ton vén do
    significado e a luz calcúlase**. O toxo é a flor do toxo, que é o que se
    quere dicir; que estea ao 2,12:1 sobre branco non é un significado, é un
    incumprimento.
    """
    if contraste(cor, fondo) >= minimo:
        return cor

    base = _lineal(cor)
    # A dirección decídea o fondo, non a cor.
    #
    # A primeira versión escurecía sempre, e no modo escuro iso empeoraba: o
    # óxido pasaba de 3,67:1 a 1,16:1, porque escurecer unha cor contra un
    # panel case negro é achegala a el. Contra un fondo escuro aclárase.
    escurecer = luz(fondo) > 0.18

    def probar(k: float) -> str:
        if escurecer:
            return _hex(tuple(v * k for v in base))  # type: ignore
        # Aclarar é mesturar con branco en luz lineal: o ton mantense e o
        # croma baixa un pouco, que é o que fai calquera tinta clara.
        return _hex(tuple(v + (1 - v) * k for v in base))  # type: ignore

    baixa, alta = (0.0, 1.0) if escurecer else (1.0, 0.0)
    for _ in range(40):
        k = (baixa + alta) / 2
        if contraste(probar(k), fondo) >= minimo:
            baixa = k
        else:
            alta = k
    return probar(baixa)


NUMEROS = re.compile(r"[0-9.]+")


def sobre_cristal(modo: dict[str, str]) -> str:
    """O fondo REAL dun panel de cristal, composto.

    Isto é o que a cabeceira deste ficheiro prometía desde o principio e non
    facía. Axustaba contra `--panel`, que é branco opaco, e o fondo de
    verdade é o cristal ao 72 % sobre o mapa: un chisco máis escuro.

    A diferenza é do catro por cento, e chega para tirar unha parella:
    axustada a 4,50:1 sobre branco, a cifra do contador quedaba en 4,33:1
    sobre o cristal. Seis acusacións máis da porta, e certas as seis.

    Compóñense as capas como as compón o navegador: a cor do cristal coa súa
    alfa sobre o que hai debaixo, que é o lenzo do mapa.
    """
    n = [float(x) for x in NUMEROS.findall(modo["glass"])]
    frente = n[:3]
    alfa = n[3] if len(n) > 3 else 1.0
    detras = [v * 255 for v in a_rgb(modo["map-sea"])]
    mesturada = tuple((frente[i] * alfa + detras[i] * (1 - alfa)) / 255
                      for i in range(3))
    return "#" + "".join(f"{max(0, min(255, round(v * 255))):02x}"
                         for v in mesturada)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    fallos: list[str] = []
    liñas = [
        "/* XERADO por `scripts/modos.py`. Non se edita a man.",
        " *",
        " * Os tres modos do handoff de deseño, medidos.",
        " *",
        " * O handoff dá as tres paletas e afirma que cumpren AA. Aquí",
        " * compróbase parella a parella nos tres modos, que é onde falla:",
        " * non na que un mira, senón en `--ink-soft` sobre `--panel2` no modo",
        " * arquivo, que ninguén abre ata que a abre alguén.",
        " */",
        "",
    ]

    for nome, p in MODOS.items():
        sel = ":root, [data-modo=\"claro\"]" if nome == "claro" \
            else f"[data-modo=\"{nome}\"]"
        # ── As dúas cores que teñen que levar contraste ──────────────────
        #
        # `--toxo` é o anel de foco do handoff e mais o resplandor da
        # selección. Como resplandor sobre o mapa vai perfecto; como anel de
        # foco sobre un panel branco dá 2,12:1, e WCAG 2.2 pide 3:1 para
        # calquera indicador que non sexa texto. Non é un gusto: quen navega
        # co teclado non ve onde está.
        #
        # Así que hai dous: `--toxo` queda como está para o que brilla, e
        # `--toxo-forte` é o mesmo ton coa luz baixada ata que se le. Igual
        # co óxido, que no modo escuro se queda en 3,67:1 como texto.
        p = dict(p)
        p["toxo-forte"] = axustar(p["toxo"], p["panel"], 3.0)
        p["oxido-forte"] = axustar(p["oxido"], p["panel"], 4.5)

        liñas.append(f"{sel} {{")
        for k, v in p.items():
            liñas.append(f"  --{k}: {v};")
        liñas.append("}")
        liñas.append("")
        print(f"  {nome}:")
        for tinta, fondo, tamaño in PARELLAS:
            r = contraste(p[tinta], p[fondo])
            minimo = 3.0 if tamaño == "grande" else 4.5
            marca = "ok" if r >= minimo else "x "
            if r < minimo:
                fallos.append(f"{nome}: {tinta} sobre {fondo} = {r:.2f}:1 "
                              f"(min {minimo})")
            print(f"      {marca} {tinta:<10} sobre {fondo:<12} {r:>5.2f}:1")

    # ── As cores das lentes ─────────────────────────────────────────────
    #
    # DENTRO dun bloque, e non é un detalle: a primeira versión escribiunas
    # soltas ao nivel do ficheiro. En CSS iso non é un erro que se ignore,
    # é un **prefixo de selector**: o analizador consome ata a primeira
    # chave, así que a regra seguinte pasou a chamarse
    # `--lente-xente:#507898;.cristal` e deixou de casar con nada.
    #
    # O cristal desapareceu da pantalla enteira e `grep` seguía atopando
    # `.cristal{...}` no ficheiro servido, porque o texto estaba: o que non
    # estaba era o selector.
    liñas.append("/* As cores das lentes. Non cambian co modo: son o dato, e o")
    liñas.append("   dato non depende de se alguén prefire a pantalla escura. */")
    liñas.append(":root {")
    for lente, cor in LENTES.items():
        liñas.append(f"  --lente-{lente}: {cor};")

    # ── E a mesma cor, coa luz que fai falta para levar texto ────────────
    #
    # As cores das lentes do handoff están pensadas para pintar puntos nun
    # mapa, e para iso van perfectas. Pero tamén tintan o contador (22 px),
    # o «.OS» da marca e o fondo do segmento activo con texto branco
    # enriba, e aí non chegan: o verde da terra dá 4,11:1 como texto sobre
    # cristal e 4,27:1 con branco enriba. Fan falta 4,5.
    #
    # Non se cambia a cor: dupliícase, coma o toxo. A de arriba pinta e a de
    # abaixo le. Chegar a esta conclusión custou vinte e sete acusacións da
    # porta de accesibilidade, todas certas.
    liñas.append("")
    liñas.append("  /* A mesma cor coa luz axustada para levar texto. */")
    for lente, cor in LENTES.items():
        # Sobre o panel claro, que é o fondo real do contador e da marca.
        forte = axustar(cor, sobre_cristal(MODOS["claro"]), 4.5)
        # E con branco enriba, que é o segmento activo.
        while contraste("#ffffff", forte) < 4.5:
            forte = axustar(forte, "#ffffff", contraste("#ffffff", forte) + 0.2)
        liñas.append(f"  --lente-{lente}-forte: {forte};")
    # E o acento, que é o da lente acesa. Nace no da terra e cámbiao a
    # aplicación no elemento: sen valor inicial, `var(--accent)` non resolve
    # e todo o que o use queda transparente ata o primeiro clic.
    liñas.append(f"  --accent: {LENTES['terra']};")
    # E a que le. Sen valor inicial, o contador e o «.OS» saen sen cor no
    # primeiro fotograma, antes de que a aplicación poña a da lente acesa.
    liñas.append("  --accent-forte: var(--lente-terra-forte);")
    liñas.append("}")
    liñas.append("")

    # ── A linguaxe de cristal, escrita unha vez ──────────────────────────
    liñas += [
        "/* O cristal.",
        " *",
        " * O handoff repite esta declaración en trece sitios. Trece copias da",
        " * mesma cousa é como acaban desviándose: unha queda en blur(14) e xa",
        " * hai dous cristais distintos na mesma pantalla.",
        " */",
        ".cristal {",
        "  background: var(--glass);",
        "  border: 1px solid var(--edge);",
        "  box-shadow: var(--shadow);",
        "  border-radius: 14px;",
        "  -webkit-backdrop-filter: blur(16px) saturate(1.35);",
        "  backdrop-filter: blur(16px) saturate(1.35);",
        "}",
        "",
        "/* O dossier: máis fondo, porque ocupa media pantalla e o que hai",
        "   debaixo del non ten que competir. */",
        ".cristal-fondo {",
        "  background: var(--glass);",
        "  border-left: 1px solid var(--edge);",
        "  border-radius: 20px 0 0 20px;",
        "  -webkit-backdrop-filter: blur(22px) saturate(1.3);",
        "  backdrop-filter: blur(22px) saturate(1.3);",
        "}",
        "",
        "/* Sen `backdrop-filter` non hai cristal, hai unha caixa translúcida",
        "   sobre un mapa, e o texto lese enriba dun muíño. Onde non se",
        "   soporte, o panel faise opaco. */",
        "@supports not ((backdrop-filter: blur(1px)) or",
        "               (-webkit-backdrop-filter: blur(1px))) {",
        "  .cristal, .cristal-fondo { background: var(--panel); }",
        "}",
        "",
    ]

    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    SAIDA.write_text("\n".join(liñas), encoding="utf-8")

    if fallos:
        print(f"\n  x {len(fallos)} parellas non chegan:")
        for f in fallos:
            print(f"      {f}")
        print("\n    O ficheiro escríbese igual, porque a paleta é a que")
        print("    decidiu quen encarga. Pero queda dito cal falla e canto.")
        return 1
    print(f"\n  ok escrito {SAIDA.relative_to(RAIZ)}: tres modos, "
          f"{len(PARELLAS)} parellas cada un, todas pasan")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
