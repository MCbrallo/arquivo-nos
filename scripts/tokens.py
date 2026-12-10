"""
O sistema de cor en tres capas, e a porta que non deixa saltalas.

Este proxecto mide en Lab e comproba distancias con CIEDE2000 desde hai
unha semana. Pero as cores escribíanse en hexadecimal e as rampas
interpolábanse en sRGB, onde **a mesma diferenza numérica non é a mesma
diferenza percibida**: unha rampa pasa por un gris embarrado no medio, e os
pasos de luminosidade que parecen iguais non o son.

`oklch()` é nativo en todos os navegadores vivos desde Chrome 111, Safari
15.4 e Firefox 113. Adoptalo non é seguir unha moda: **é rematar o que este
proxecto empezou cando decidiu medir en Lab en vez de en RGB**.

## As tres capas, e cada unha só fala coa de arriba

**1. Primitivos.** A rampa neutra en OKLCH, con croma cero porque o voo de
1956 dixo que o país é neutro (`a* = 0,00`, `b* = 0,00` nas quince
mostras). Máis os acentos medidos das fotografías propias.

**2. Papeis.** O que un compoñente pode nomear: superficies, filetes,
tintas. Ningún compoñente toca un primitivo.

**3. Compoñentes.** Só papeis. Se un precisa unha cor que non existe como
papel, **é que falta un papel**, non que se poida escribir un hexadecimal.

## O que comproba

Non se limita a xerar. Para cada parella de tinta e papel que se declara
utilizable, **calcula o contraste real e falla se non chega**. Iso obriga a
converter OKLCH a sRGB de verdade, que é o que fai a metade deste ficheiro.

Unha parella que non pase non se escribe, e dise cal. Un sistema de cor que
declara combinacións que non se len é un catálogo, non un sistema.

Escribe `packages/core/cor.css`.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

# Escribe SÓ a cor.
#
# A primeira versión escribía en `tokens.css`, que xa existía e levaba
# dentro as tipografías, os espazamentos e as duracións. Sobrescribiuno e
# a aplicación quedou sen `--gal-serif` nin `--gal-esp-*`, todos en uso.
#
# A cor xérase e as demais fichas escríbense a man, así que non poden
# compartir ficheiro: unha xeración borraría o outro. `tokens.css` queda co
# que se escribe, e a cor vive aquí.
SAIDA = RAIZ / "packages" / "core" / "cor.css"
MEDIDA = RAIZ / "data" / "bronze" / "paleta" / "medida.json"

# WCAG 2.1 para texto normal e para texto grande.
CONTRASTE = 4.5
CONTRASTE_GRANDE = 3.0


# ── OKLCH a sRGB ─────────────────────────────────────────────────────────
#
# Fai falta para calcular contraste, que se mide sobre luminancia relativa
# en sRGB. Sen isto o sistema declararía parellas sen saber se se len.
#
# Matrices de Björn Ottosson, que é quen definiu Oklab en 2020.

def oklch_a_srgb(L: float, C: float, H: float) -> tuple[int, int, int]:
    """L en 0..1, C en 0..0.4, H en graos."""
    a = C * math.cos(math.radians(H))
    b = C * math.sin(math.radians(H))

    l_ = L + 0.3963377774 * a + 0.2158037573 * b
    m_ = L - 0.1055613458 * a - 0.0638541728 * b
    s_ = L - 0.0894841775 * a - 1.2914855480 * b

    l, m, s = l_ ** 3, m_ ** 3, s_ ** 3

    r = +4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s
    g = -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s
    bl = -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s

    def gamma(x: float) -> int:
        x = max(0.0, min(1.0, x))
        v = 12.92 * x if x <= 0.0031308 else 1.055 * (x ** (1 / 2.4)) - 0.055
        return int(round(max(0.0, min(1.0, v)) * 255))

    return (gamma(r), gamma(g), gamma(bl))


def _lineal(c: int) -> float:
    x = c / 255.0
    return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4


def luminancia(rgb: tuple[int, int, int]) -> float:
    r, g, b = (_lineal(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contraste(a: tuple[int, int, int], b: tuple[int, int, int]) -> float:
    la, lb = luminancia(a), luminancia(b)
    if la < lb:
        la, lb = lb, la
    return (la + 0.05) / (lb + 0.05)


# ── Capa 1: os primitivos ────────────────────────────────────────────────
#
# A rampa neutra. Croma cero porque a medida do voo de 1956 deu croma cero:
# non é unha escolla estética, é o que dixo a fotografía.
#
# Doce chanzos e non máis. Cada un ten que ter un traballo; unha rampa de
# vinte é unha rampa que ninguén sabe usar.
NEUTROS = [98, 96, 93, 88, 80, 70, 58, 46, 36, 26, 16, 8]

# Os acentos medidos. O ton e o croma saen das fotografías que a propia
# páxina amosa; a luminosidade axústase para que a rampa sexa regular.
# Van co prefixo `c-` porque un primitivo e un papel non se poden chamar
# igual: `--aviso: var(--aviso)` é unha referencia circular, o navegador
# descártaa e a cor desaparece sen dar erro. Pasou á primeira xeración.
ACENTOS = {
    "c-azul": (0.52, 0.11, 248),      # o profundo de sempre, en OKLCH
    "c-azul-claro": (0.72, 0.09, 246),
    "c-aviso": (0.62, 0.13, 62),      # óxido: o que hai que mirar
    "c-risco": (0.47, 0.16, 27),      # granate: o que está mal
    "c-verde": (0.55, 0.09, 155),     # o que segue vivo
}

# ── Capa 2: os papeis ────────────────────────────────────────────────────
#
# O que un compoñente pode nomear. A clave é o nome do papel e o valor é o
# primitivo do que sae.
PAPEIS = {
    # superficies
    "fondo": "n-96",
    "papel": "n-98",
    "papel-alto": "n-93",
    "papel-fondo": "n-88",
    # liñas
    "filete": "n-80",
    "filete-feble": "n-88",
    # tintas
    "tinta": "n-16",
    "tinta-2": "n-36",
    "tinta-feble": "n-46",
    # o dato
    "acento": "c-azul",
    "acento-feble": "c-azul-claro",
    "aviso": "c-aviso",
    "risco": "c-risco",
    "vivo": "c-verde",
}

# As parellas que se declaran utilizables. Cada liña é unha afirmación:
# «este texto pode ir sobre este fondo». Se non chega ao contraste, o
# sistema non se escribe.
PARELLAS = [
    ("tinta", "papel"), ("tinta", "fondo"), ("tinta", "papel-alto"),
    ("tinta-2", "papel"), ("tinta-2", "fondo"),
    ("tinta-feble", "papel"), ("tinta-feble", "fondo"),
    ("acento", "papel"), ("acento", "fondo"),
    ("aviso", "papel"), ("risco", "papel"), ("vivo", "papel"),
]
# As que só se admiten en tamaño grande, e dise.
PARELLAS_GRANDES = [("acento-feble", "papel"), ("acento-feble", "fondo")]


def axustar(L: float, C: float, H: float, fondos: list[tuple[int, int, int]],
            minimo: float) -> float:
    """Baixa a luz ata que a cor se lea sobre todos os seus fondos.

    O ton e o croma non se tocan: veñen do significado (o óxido é o aviso,
    o granate é o risco) e das fotografías medidas. **O que se axusta é a
    luz**, que é o que decide se algo se le.

    Isto é o contrario de escoller unha cor bonita e despois comprobala.
    Aquí a lexibilidade non é un exame que a cor aproba ou suspende: é o
    que determina a cor.
    """
    baixa, alta = 0.10, L
    for _ in range(40):
        med = (baixa + alta) / 2
        c = oklch_a_srgb(med, C, H)
        if all(contraste(c, f) >= minimo for f in fondos):
            baixa = med
        else:
            alta = med
    # `baixa` é a luz máis alta que aínda cumpre. Se nin a máis escura
    # cumpre, devólvese igual e a porta acusará.
    return round(baixa, 3)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")

    prim: dict[str, tuple[float, float, float]] = {}
    for L in NEUTROS:
        prim[f"n-{L:02d}"] = (L / 100, 0.0, 0.0)
    prim.update(ACENTOS)

    rgb = {k: oklch_a_srgb(*v) for k, v in prim.items()}

    # ── Axuste: a luz decídea o contraste, non o gusto ────────────────────
    axustados: list[tuple[str, float, float]] = []
    for tinta, papeis, minimo in (
        ("c-aviso", ["papel", "fondo"], CONTRASTE),
        ("c-risco", ["papel", "fondo"], CONTRASTE),
        ("c-verde", ["papel", "fondo"], CONTRASTE),
        ("c-azul", ["papel", "fondo"], CONTRASTE),
        ("c-azul-claro", ["papel", "fondo"], CONTRASTE_GRANDE),
    ):
        L, C, H = prim[tinta]
        fondos = [rgb[PAPEIS[p]] for p in papeis]
        novo = axustar(L, C, H, fondos, minimo)
        if abs(novo - L) > 0.002:
            axustados.append((tinta, L, novo))
            prim[tinta] = (novo, C, H)
            rgb[tinta] = oklch_a_srgb(novo, C, H)

    # ── A porta ──────────────────────────────────────────────────────────
    fallos: list[str] = []
    medidas: list[tuple[str, str, float, bool]] = []
    for tinta, papel in PARELLAS:
        c = contraste(rgb[PAPEIS[tinta]], rgb[PAPEIS[papel]])
        medidas.append((tinta, papel, c, c >= CONTRASTE))
        if c < CONTRASTE:
            fallos.append(f"«{tinta}» sobre «{papel}» dá {c:.2f}:1 e fan "
                          f"falta {CONTRASTE}")
    for tinta, papel in PARELLAS_GRANDES:
        c = contraste(rgb[PAPEIS[tinta]], rgb[PAPEIS[papel]])
        medidas.append((tinta, papel, c, c >= CONTRASTE_GRANDE))
        if c < CONTRASTE_GRANDE:
            fallos.append(f"«{tinta}» sobre «{papel}» dá {c:.2f}:1 e fan "
                          f"falta {CONTRASTE_GRANDE} aínda sendo texto grande")

    if fallos:
        print(f"  x {len(fallos)} parellas declaradas que non se len:")
        for f in fallos:
            print(f"      {f}")
        print("\n    Non se escribe o ficheiro. Un sistema que declara")
        print("    combinacións ilexibles é un catálogo, non un sistema.")
        return 1

    # ── O ficheiro ───────────────────────────────────────────────────────
    ln = [
        "/* XERADO por `scripts/tokens.py`. Non se edita a man.",
        " *",
        " * Tres capas, e cada unha só fala coa de arriba:",
        " *",
        " *   1. primitivos   a rampa en OKLCH, croma cero nos neutros",
        " *   2. papeis       o que un compoñente pode nomear",
        " *   3. compoñentes  só papeis, nunca un primitivo nin un hex",
        " *",
        " * Aquí só hai COR. As tipografías, os espazamentos e as duracións",
        " * escríbense a man en `tokens.css`, e por iso non comparten",
        " * ficheiro: unha xeración borraría o outro.",
        " *",
        " * A rampa é neutra porque a medida do voo americano de 1956 deu",
        " * croma cero nas quince mostras: non é unha escolla estética, é o",
        " * que dixo a fotografía.",
        " *",
        f" * As {len(PARELLAS)} parellas declaradas comprobáronse por contraste",
        " * antes de escribir isto. Se algunha non chegase, non habería",
        " * ficheiro.",
        " */",
        "",
        ":root {",
        "  /* ── 1. primitivos ────────────────────────────────────────── */",
    ]
    for k in [f"n-{L:02d}" for L in NEUTROS]:
        L, C, H = prim[k]
        r, g, b = rgb[k]
        ln.append(f"  --{k}: oklch({L * 100:.0f}% 0 0);"
                  f"  /* {r:02x}{g:02x}{b:02x} */".replace("/*  ", "/* #"))
    ln.append("")
    for k in ACENTOS:
        L, C, H = prim[k]
        r, g, b = rgb[k]
        ln.append(f"  --{k}: oklch({L * 100:.0f}% {C:.3f} {H:.0f});"
                  f"  /* #{r:02x}{g:02x}{b:02x} */")

    ln += ["", "  /* ── 2. papeis ────────────────────────────────────────────── */"]
    for nome, de in PAPEIS.items():
        ln.append(f"  --{nome}: var(--{de});")

    ln += ["", "  /* As tintas que se poden usar sobre cada papel, medidas: */"]
    for tinta, papel, c, ok in medidas:
        ln.append(f"  /*   {tinta:<14} sobre {papel:<12} {c:>5.2f}:1 */")
    ln.append("}")

    SAIDA.parent.mkdir(parents=True, exist_ok=True)
    SAIDA.write_text("\n".join(ln) + "\n", encoding="utf-8")

    print(f"  {len(prim)} primitivos · {len(PAPEIS)} papeis · "
          f"{len(medidas)} parellas comprobadas")
    if axustados:
        print(f"\n  {len(axustados)} acentos baixaron de luz ata ser lexibles:")
        for nome, antes, despois in axustados:
            print(f"      {nome:<12} {antes * 100:.0f} % -> {despois * 100:.0f} %")
    print(f"\n  a rampa neutra, de {NEUTROS[0]} % a {NEUTROS[-1]} % de luz:")
    print("      " + "  ".join(
        f"#{rgb[f'n-{L:02d}'][0]:02x}{rgb[f'n-{L:02d}'][1]:02x}{rgb[f'n-{L:02d}'][2]:02x}"
        for L in NEUTROS[:6]))
    print("      " + "  ".join(
        f"#{rgb[f'n-{L:02d}'][0]:02x}{rgb[f'n-{L:02d}'][1]:02x}{rgb[f'n-{L:02d}'][2]:02x}"
        for L in NEUTROS[6:]))
    print("\n  as parellas máis xustas:")
    for tinta, papel, c, ok in sorted(medidas, key=lambda x: x[2])[:4]:
        print(f"      {tinta:<14} sobre {papel:<12} {c:>5.2f}:1")
    print(f"\n  ok escrito {SAIDA.relative_to(RAIZ)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
