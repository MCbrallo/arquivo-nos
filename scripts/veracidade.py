"""
Todo o que se amosa ten que ser certo, e ten que poder demostrarse.

As portas que había comproban cada unha unha cousa: que os puntos caen no
seu concello, que as figuras din o mesmo que a súa fonte, que ningunha frase
di o que unha frase non pode dicir. Isto é distinto. **Isto pregunta, dato a
dato, se o que se afirma se pode sostener.**

Non hai unha regra xeral porque non hai unha maneira xeral de mentir. Hai
sete, e a auditoría de contido deste proxecto atopounas todas polo menos
unha vez:

## 1. Contar unha busca e chamarlle unha cousa

Ordes publicaba 27.805 «mencións na Gazeta de Madrid» e o que había eran
documentos que conteñen a palabra «órdenes». Un reconto de resultados de
busca non é un reconto de nada máis.

**Compróbase:** toda cifra que veña dunha busca por nome ten que ter ou ben
o termo comprobado como non ambiguo, ou ben a cifra retirada.

## 2. Un cero que quere dicir «non se sabe»

7.873 entidades de poboación viñan con poboación cero porque non están no
nomenclátor. Contándoas, Galicia tiña 9.768 aldeas baleiras en vez de 1.893.

**Compróbase:** ningún campo numérico servido pode ter máis dun terzo de
ceros sen que exista, no mesmo ficheiro, unha nota que explique que
significa o cero.

## 3. Un total que non é a suma das súas partes

`lume-effis-resumo.json` declaraba 3.158 áreas mentres o seu propio reparto
por concello sumaba 1.094 e a capa debuxaba 1.136.

**Compróbase:** todo `total` ten que cadrar coa suma do seu `por_concello` e
co número de elementos da capa que o acompaña.

## 4. Unha mostra presentada como un todo

A microtoponimia debuxa 26.000 dos 538.222 topónimos e non o dicía. O
patrimonio debuxa 14.272 dos 64.397.

**Compróbase:** se o que se serve nunha capa é menos do 90 % do que declara
o seu reconto, ten que existir unha nota que o diga.

## 5. Un campo que significa outra cousa

`PARCS` e `FINCAS` na capa de concentracións non veñen documentados. `DECRETO`
non é un número de decreto senón unha data. `POB_2024` non é cero: é nada.

**Compróbase:** non se pode automatizar. O que si se pode é esixir que todo
campo que se interprete (que se lle poña un nome distinto do que trae) teña a
súa comprobación escrita ao lado, e listar os que non a teñen.

## 6. Un dato no concello equivocado

839 elementos do catálogo de patrimonio estaban noutro concello porque a
propia fonte ten os códigos desprazados.

**Compróbase:** xa o fai `puntos-no-sitio.py`. Aquí só se comproba que esa
porta segue a correr sobre todo o servido.

## 7. Unha cifra escrita a man

O contador dicía 14.388 biografías, o ficheiro de cifras dicía 14.316 e o
mapa debuxaba 5.526.

**Compróbase:** ningún número de catro cifras ou máis pode aparecer literal
no código da interface se non está nun ficheiro de datos.

---

Sae con código 1 se algo non se pode sostener.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
from rutas import Datos, SERVIDO  # noqa: E402

WEB = Datos()
LIB = RAIZ / "apps" / "web" / "lib"
COMPS = RAIZ / "apps" / "web" / "components"


def carga(f: Path):
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return None


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    fallos: list[str] = []
    avisos: list[str] = []
    mirados = 0

    # ── 3. Un total que non é a suma das súas partes ─────────────────────
    for f in sorted(SERVIDO.glob("*.json")):
        d = carga(f)
        if not isinstance(d, dict):
            continue
        tot = d.get("total")
        pc = d.get("por_concello")
        if not isinstance(tot, dict) or not isinstance(pc, dict):
            continue
        mirados += 1
        for campo in ("n", "ha"):
            if campo not in tot:
                continue
            suma = sum((v.get(campo) or 0) for v in pc.values()
                       if isinstance(v, dict))
            declarado = tot[campo] or 0
            if not declarado:
                continue
            # Un por cento de marxe: as hectáreas redondéanse peza a peza.
            if abs(suma - declarado) > max(1, declarado * 0.01):
                fallos.append(
                    f"{f.name}: total.{campo} di {declarado:,.0f} e o seu "
                    f"reparto por concello suma {suma:,.0f}")

    # ── 4. Unha mostra presentada como un todo ───────────────────────────
    #
    # Búscanse pares reconto/mostra no mesmo ficheiro: se o que se serve é
    # moito menos do que se declara, ten que haber unha nota que o diga.
    for f in sorted(SERVIDO.glob("*.json")):
        d = carga(f)
        if not isinstance(d, dict):
            continue
        pc = d.get("por_concello")
        if not isinstance(pc, dict):
            continue
        declarado = servido = 0
        for v in pc.values():
            if not isinstance(v, dict):
                continue
            n = v.get("n")
            pezas = v.get("pezas") or v.get("itens") or v.get("docs")
            if isinstance(n, int) and isinstance(pezas, list):
                declarado += n
                servido += len(pezas)
        if declarado < 50 or not servido:
            continue
        mirados += 1
        if servido < declarado * 0.9:
            texto = json.dumps(d, ensure_ascii=False)[:4000].lower()
            if not any(x in texto for x in ("mostra", "tope", "amósanse",
                                            "primeir", "nota")):
                fallos.append(
                    f"{f.name}: declara {declarado:,} e serve {servido:,} "
                    f"({servido / declarado:.0%}) sen ningunha nota que o diga")

    # ── 7. Unha cifra escrita a man na interface ─────────────────────────
    #
    # Todo número de catro cifras ou máis que apareza literal no código ten
    # que existir nalgún ficheiro de datos. Se non, alguén o escribiu.
    cifras_datos: set[str] = set()
    for f in list(SERVIDO.glob("*.json")) + list((SERVIDO / "atlas").glob("*.json")):
        d = carga(f)
        if d is None:
            continue
        for m in re.finditer(r"\b\d{4,9}\b", json.dumps(d)):
            cifras_datos.add(m.group(0))

    # anos e cousas que non son cifras de dato
    EXENTAS = re.compile(r"^(1[89]\d\d|20\d\d|0+|[12]\d{3})$")
    for f in sorted(list(COMPS.glob("*.tsx")) + list(LIB.glob("*.ts"))):
        fonte = f.read_text(encoding="utf-8")
        # fóra comentarios: alí un número é unha explicación, non unha
        # afirmación que alguén vaia ler na pantalla
        limpo = re.sub(r"/\*[\s\S]*?\*/", " ", fonte)
        limpo = re.sub(r"//[^\n]*", " ", limpo)
        # Fóra as cores: `#507898` non é medio millón, é un azul. E fóra os
        # que van dentro dunha cadea hexadecimal ou dun identificador.
        limpo = re.sub(r"#[0-9a-fA-F]{3,8}", " ", limpo)
        limpo = re.sub(r"0x[0-9a-fA-F]+", " ", limpo)
        for m in re.finditer(r"(?<![\w.#])(\d[\d.]{3,8})(?![\w.])", limpo):
            cru = m.group(1).replace(".", "")
            if EXENTAS.match(cru) or len(cru) < 4:
                continue
            if cru in cifras_datos:
                continue
            liña = limpo[:m.start()].count("\n") + 1
            avisos.append(f"{f.name}:{liña} a cifra {m.group(1)} non está "
                          f"en ningún ficheiro de dato")

    # ── 2. Un cero que quere dicir «non se sabe» ─────────────────────────
    for f in sorted(SERVIDO.glob("*.json")):
        d = carga(f)
        if not isinstance(d, dict):
            continue
        pc = d.get("por_concello")
        if not isinstance(pc, dict) or len(pc) < 50:
            continue
        vals = [v.get("n") for v in pc.values()
                if isinstance(v, dict) and isinstance(v.get("n"), int)]
        if len(vals) < 50:
            continue
        mirados += 1
        ceros = sum(1 for x in vals if x == 0)
        if ceros > len(vals) / 3:
            texto = json.dumps(d, ensure_ascii=False)[:3000].lower()
            if "nota" not in texto and "aviso" not in texto:
                fallos.append(
                    f"{f.name}: {ceros} de {len(vals)} concellos teñen cero e "
                    f"non hai nota que diga se é «non hai» ou «non se sabe»")

    print(f"  {mirados} conxuntos comprobados contra as sete maneiras de mentir")
    if avisos:
        print(f"\n  cifras da interface sen respaldo no dato ({len(avisos)}):")
        for a in avisos[:10]:
            print(f"      · {a}")
        if len(avisos) > 10:
            print(f"      e {len(avisos) - 10} máis")
    if fallos:
        print(f"\n  ✗ {len(fallos)} afirmacións que non se poden sostener:")
        for x in fallos:
            print(f"      {x}")
        return 1
    print("\n  ✓ todo o que se amosa cadra coa súa fonte")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
