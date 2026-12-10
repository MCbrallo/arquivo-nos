"""
Unha ligazón cun segundo interrogante non trae a imaxe: trae un cadrado gris.

As 1.816 fotografías de época que se serven veñen coa vista previa que dá
Europeana, e esa vista previa chega así:

    https://api.europeana.eu/thumbnail/v2/url.json
        ?uri=http%3A%2F%2F...imagen_id.do%3FidImagen%3D12224937
        ?type=IMAGE

**Dous interrogantes.** O segundo tiña que ser un `&`. Nunha cadea de
consulta só o primeiro separa; a partir de aí sepárase con `&`, e o que vén
detrás dun segundo interrogante non é un parámetro, é lixo dentro do valor
do anterior.

Europeana non devolve un erro por iso. Devolve **200 e unha imaxe de 2.319
bytes**, que é o seu debuxo de «aquí non hai nada». A mesma ligazón co `&`
devolve 22.617 bytes e a fotografía de verdade.

Así que os 121 concellos que teñen retrato histórico amosaban todos un
cadrado gris, e ningunha porta o notaba: o ficheiro tiña o campo, a imaxe
respondía 200, e o que fallaba era o contido.

## Por que non se arranxa no conector

Arránxase, e debe arranxarse. Pero volver colleitar Europeana custa
peticións reais e a clave está pendente de rotar. Isto repara o que xa está
servido, é determinista e non depende da rede.

## O que se repara, e o que non

Só a segunda e seguintes aparicións de `?` **dentro dunha cadea de consulta
xa aberta**. Non se toca unha URL cun só interrogante, nin unha sen ningún,
nin nada que non sexa unha URL. Non se adiviña: se hai dúbida, déixase.

Sae con código 1 se despois de reparar aínda queda algunha.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

from rutas import SERVIDO  # noqa: E402

# `http...?algo?outro` → o segundo `?` en diante pasa a `&`.
#
# Esíxese que empece por http para non tocar texto que non é unha ligazón, e
# córtase no primeiro espazo ou comiña, que é onde remata unha URL dentro
# dun JSON.
ROTA = re.compile(r'(https?://[^\s"\\]*\?[^\s"\\]*?)\?([^\s"\\]*)')


def reparar(texto: str) -> tuple[str, int]:
    n = 0

    def cambia(m: re.Match) -> str:
        nonlocal n
        n += 1
        return f"{m.group(1)}&{m.group(2)}"

    # En bucle: unha URL pode levar tres interrogantes, e a expresión só
    # arranxa un por pasada.
    anterior = None
    while anterior != texto:
        anterior = texto
        texto = ROTA.sub(cambia, texto)
    return texto, n


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    tocados: list[tuple[str, int]] = []
    total = 0

    for f in sorted(SERVIDO.rglob("*.json")):
        try:
            texto = f.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        if "?" not in texto:
            continue
        novo, n = reparar(texto)
        if not n:
            continue
        # Non se escribe nada que non siga sendo JSON válido. Unha reparación
        # que rompe o ficheiro é peor ca a avaría.
        try:
            json.loads(novo)
        except ValueError:
            print(f"  x {f.name}: a reparación rompería o JSON, déixase")
            return 1
        f.write_text(novo, encoding="utf-8")
        tocados.append((str(f.relative_to(RAIZ)), n))
        total += n

    if not tocados:
        print("  ningunha ligazón servida ten un segundo interrogante")
        return 0

    tocados.sort(key=lambda x: -x[1])
    print(f"  {total:,} ligazóns reparadas en {len(tocados)} ficheiros")
    for nome, n in tocados[:8]:
        print(f"     {n:>6,}  {nome}")
    if len(tocados) > 8:
        print(f"     e {len(tocados) - 8} ficheiros máis")
    print("\n  ok o segundo interrogante era un & en todas elas")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
