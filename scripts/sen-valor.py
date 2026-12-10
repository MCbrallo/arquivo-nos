"""
«Descoñecido» non é un nome.

Na ficha dun concello líase isto:

    Aquí gravouse «Aquí vimos los dos reyes» en 1980,
    contado por Descoñecido.

Descoñecido non contou nada. É o que o arquivo escribe cando non sabe quen
falaba, e ao imprimilo como se fose un nome, a frase afirma algo que ninguén
afirmou: que a gravación ten informante e que se chama así.

Isto é o mesmo erro que este proxecto leva meses evitando noutros sitios, e
aquí colouse por unha razón concreta: **o código pregunta se o campo está
baleiro, e o campo non está baleiro**. Ten dentro a palabra que significa
baleiro.

    quen = p.get("inf")
    ... f", contado por {quen}." if quen else "."

`"Descoñecido"` é verdadeiro. Así que se imprime.

## Que fai isto

Percorre todo o que se serve buscando os valores que significan ausencia e
que están gardados como se fosen presenza: «Descoñecido», «Anónimo», «s.n.»,
«sen título», «unknown», un guión solo. E convérteos en ausencia de verdade,
que é `null`, para que a comprobación de sempre funcione.

Non se borra o dato: **non había dato**. O que se borra é a aparencia de que
o había.

## Por que unha porta e non un arranxo nunha frase

Porque a frase das gravacións non era a única. Medido a primeira vez: 130
informantes, 8 informantes máis noutra grafía, 3 tipoloxías de patrimonio
que son un guión, 2 autores e unha data que di «unknown». Cada un deles
saíra dun arquivo distinto e chegaría a unha frase distinta.

Arranxar a frase deixa o dato mentindo para a seguinte frase que o lea.
"""

from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
from rutas import Datos  # noqa: E402

WEB = Datos()

# O que significa «non se sabe» nos arquivos dos que bebemos.
#
# Compróbase contra a cadea ENTEIRA e non contra un anaco: hai un lugar que
# se chama «O Anonimo» e un autor que asina «S. Novoa». Un valor que sexa
# exactamente a palabra é o marcador; a palabra dentro dunha frase é a
# palabra.
BALEIRO = re.compile(
    r"^\s*(desco[ñn]ecid[oa]s?|desconocid[oa]s?|an[óo]nim[oa]s?|"
    r"sen datos|sin datos|sen data|sen nome|sen t[íi]tulo|sin t[íi]tulo|"
    r"s\.\s*n\.?|s/n|n/a|n\.d\.|null|none|nulo|unknown|undefined|"
    r"-{1,3}|—|\?+|\.\.\.)\s*$", re.I)

# Onde NON se toca. `-` é un valor lexítimo nunha escala e nun eixe.
FÓRA = {"estilo.json", "estilo-modos.json", "mascara.json", "concellos.geojson"}


def limpar(o):
    """Devolve (valor limpo, cantos se baleiraron)."""
    if isinstance(o, dict):
        n = 0
        for k, v in list(o.items()):
            o[k], m = limpar(v)
            n += m
        return o, n
    if isinstance(o, list):
        n = 0
        for i, v in enumerate(o):
            o[i], m = limpar(v)
            n += m
        return o, n
    if isinstance(o, str) and BALEIRO.match(o):
        return None, 1
    return o, 0


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    tocados = Counter()
    total = 0

    for f in sorted(WEB.rglob("*.json")):
        if f.name in FÓRA or f.stat().st_size > 26_000_000:
            continue
        try:
            d = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        d, n = limpar(d)
        if not n:
            continue
        f.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")),
                     encoding="utf-8")
        tocados[f.name] += n
        total += n

    if total:
        print(f"  {total} valores que significaban «non se sabe» pasaron a "
              f"ser ausencia, en {len(tocados)} ficheiros:")
        for nome, n in tocados.most_common(8):
            print(f"      {n:>5}  {nome}")
        print("\n    Non se borrou ningún dato: non había dato. O que se")
        print("    borrou foi a aparencia de que o había.")
    else:
        print("  ok ningún «Descoñecido» servido como se fose un nome")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
