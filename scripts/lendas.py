"""
Ningunha capa se acende sen dicir o que se está a ver.

## Por que existe esta porta

A lenda da concentración parcelaria dicía isto:

    841 zonas con acordo firme sobre 412.329 hectáreas. Dentro delas,
    3.556.906 parcelas pasaron a ser 669.343 fincas.

Todo certo, e así non se entende. A frase dá por sabido o principal, que é **que
é unha concentración parcelaria**, e sen iso as cifras non informan de nada:
son decoración numérica.

O mesmo pasaba co monte veciñal en man común, que é probablemente a figura
xurídica máis rara e máis importante deste país, e no mapa era unha mancha
verde cunha cifra ao lado.

Así que a partir de aquí unha lenda ten que dicir catro cousas, e as dúas
primeiras son obrigatorias:

  1. **`que`** — que é isto, sen dar nada por sabido
  2. **`porque`** — por que importa, que é o que ningún dato di de si mesmo
  3. **`anos`** — de cando é, porque un mapa sen data parece de hoxe
  4. **`aviso`** — como NON hai que lelo

E a fonte, que non se escribe na lenda: sae de `fontes.json` pola `peza`,
que é a mesma cadea que xa usa o caixón de evidencia.

## O que se comproba

  1. **Cada lenda ten `que` e `porque`**, e con corpo: «é unha capa»
     tampouco explica nada, así que se esixe un mínimo de texto.
  2. **Cada `peza` da lenda resolve a unha peza da folla de fontes.** Isto
     cazou á primeira que a lenda de Os Destacados declaraba
     `peza: "wikidata"`, que é o ID dunha FONTE e non dunha peza: o caixón
     de evidencia abríase baleiro e ninguén o vira.
  3. **Cada capa de `CAPAS` ten `que` e `porque`**, que son as que pasan
     pola rama xenérica da lenda.

## Como se le o ficheiro

Non se analiza TypeScript. Córtase o construtor da lenda en anacos por cada
`return {`, e cada anaco lévase os seus campos ata o seguinte: un campo
pertence sempre ao `return` que o precede. É bruto e é estable, que é o que
lle pedimos a unha porta.

    python scripts/lendas.py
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
ATLAS = WEB / "atlas"
FONTE = RAIZ / "apps" / "web" / "components" / "Atlas.tsx"
LIB = RAIZ / "apps" / "web" / "lib" / "atlas.ts"

MINIMO = 40      # caracteres de texto: menos ca isto non é unha explicación
MINIMO_LENDAS = 12
MINIMO_CAPAS = 9

# ## E un teito, que é o que faltaba
#
# A lenda medrou ata chocar coa escala do mapa: aberta chegaba aos
# catrocentos oitenta píxeles e a de Os Camiños quedaba a tres píxeles da
# barra de escala nunha pantalla ao 125 %. Non hai maneira de arranxar iso
# co CSS, porque o que sobra é texto.
#
# Así que hai teito, e mídese en caracteres porque é o que se pode contar
# sen abrir un navegador. Un `que` de cento vinte cabe en tres liñas da
# columna; un de douscentos, en cinco, e cinco liñas por tres bloques xa
# non collen.
TEITO = {"que": 130, "porque": 115, "aviso": 130}


def campo(anaco: str, chave: str) -> str:
    """O texto crú dun campo do bloque, sen importar a sangría.

    Párase tamén nun comentario. Sen iso, un `//` entre dous campos metíase
    dentro do primeiro e a conta saía o dobre: a lenda de Os Destacados
    medía 186 caracteres nun texto de 72.
    """
    m = re.search(rf"\n\s+{chave}: ([\s\S]*?)"
                  rf"(?=\n\s+[\w]+:|\n\s*//|\n\s*/\*|\n\s*\}};|$)", anaco)
    return m.group(1) if m else ""


def variantes(cru: str) -> list[str]:
    """As pólas dun campo que é un ternario.

    `que: comunalOn ? "unha cousa" : "outra"` amosa UNHA das dúas e nunca
    as dúas xuntas, así que medir a suma é medir algo que non existe.
    Pártese polas pólas e despois mídese a máis longa.
    """
    if not re.search(r"\n\s*\? ", cru):
        return [cru]
    pezas = re.split(r"\n\s*[?:] ", cru)
    return [p for p in pezas if p.strip()] or [cru]


def limpo(t: str) -> str:
    """Só as letras que se van ver.

    O que vai dentro de `${…}` non se le: o que se le é o que devolve, que
    case sempre é unha cifra. Contar `glMilbateasMetaconcesion` como
    vintecinco caracteres facía que un texto de cento vinte medise cento
    cincuenta e a porta pedise recortar o que xa estaba curto.
    """
    t = re.sub(r"\$\{[^}]*\}", "123456", t)
    return re.sub(r"[^\wáéíóúüñÁÉÍÓÚÑ ]", "", t).strip()


def mide(anaco: str, chave: str) -> int:
    """Canto texto amosa de verdade un campo, na súa póla máis longa."""
    return max((len(limpo(v)) for v in variantes(campo(anaco, chave))),
               default=0)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    fonte = FONTE.read_text(encoding="utf-8")
    lib = LIB.read_text(encoding="utf-8")
    folla = json.loads((ATLAS / "fontes.json").read_text(encoding="utf-8"))
    pezas = folla.get("pezas") or {}
    fallos: list[str] = []

    # ── 1. As lendas do construtor ───────────────────────────────────────
    i = fonte.index("const lenda: LendaDoMapa | null")
    j = fonte.index("const lendaVista", i)
    corpo = fonte[i:j]

    anacos = [a for a in re.split(r"\n\s+return \{", corpo)[1:]]
    nomes: list[str] = []
    for a in anacos:
        peza = (re.search(r'peza: "([\w_]+)"', a) or [None, None])[1]
        titulo = limpo(campo(a, "titulo").split("\n")[0])[:40] or "(sen título)"
        nomes.append(titulo)
        xenerica = "p.que" in a or "CAPAS[" in a
        if not xenerica:
            for chave in ("que", "porque"):
                v = limpo(campo(a, chave))
                if not v:
                    fallos.append(f"a lenda «{titulo}» non di «{chave}»")
                elif len(v) < MINIMO:
                    fallos.append(f"a lenda «{titulo}» di «{chave}» en "
                                  f"{len(v)} caracteres: iso non explica nada")
            for chave, teito in TEITO.items():
                n = mide(a, chave)
                if n > teito:
                    fallos.append(f"a lenda «{titulo}» ten «{chave}» de "
                                  f"{n} caracteres e o teito é {teito}: "
                                  f"aberta chocaría coa escala do mapa")
        if peza and peza not in pezas:
            fallos.append(f"a lenda «{titulo}» declara a peza «{peza}», que "
                          f"non existe na folla de fontes")
    if len(anacos) < MINIMO_LENDAS:
        fallos.append(f"só se recoñeceron {len(anacos)} lendas: ou mudou a "
                      f"forma do ficheiro ou desapareceron")

    # ── 2. As capas de puntos, que sacan a lenda da táboa ────────────────
    #
    # Ancórase no «= {» e non no primeiro «{»: a táboa leva agora un tipo
    # escrito e o primeiro «{» é o do tipo.
    m = re.search(r"export const CAPAS[\s\S]*?=\s*\{([\s\S]*?)\n\};", lib)
    capas: dict[str, str] = {}
    if not m:
        fallos.append("non se atopa a táboa CAPAS en lib/atlas.ts")
    else:
        for anaco in re.split(r"\n  (?=[\w_]+: \{)", "\n" + m.group(1)):
            cm = re.match(r"\s*([\w_]+): \{", anaco)
            if cm:
                capas[cm.group(1)] = anaco
    for chave, anaco in capas.items():
        for c in ("que", "porque"):
            v = limpo(campo(anaco, c))
            if len(v) < MINIMO:
                fallos.append(f"a capa «{chave}» de CAPAS non di «{c}» ou "
                              f"dío en {len(v)} caracteres")
        for c, teito in TEITO.items():
            n = mide(anaco, c)
            if n > teito:
                fallos.append(f"a capa «{chave}» ten «{c}» de {n} "
                              f"caracteres e o teito é {teito}")
        if chave not in pezas:
            fallos.append(f"a capa «{chave}» non ten peza na folla de fontes")
    if len(capas) < MINIMO_CAPAS:
        fallos.append(f"só se leron {len(capas)} capas de CAPAS: eran "
                      f"{MINIMO_CAPAS}")

    print(f"  {len(anacos)} lendas no mapa · {len(capas)} capas de puntos · "
          f"{len(pezas)} pezas na folla de fontes")
    for n in nomes[:5]:
        print(f"      {n}")
    print(f"      … e {max(0, len(nomes) - 5)} máis")

    if fallos:
        print()
        for f in fallos[:14]:
            print(f"  ✗ {f}")
        return 1
    print("\n  ✓ toda capa acesa di o que é, por que importa e quen o dá")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
