"""
Porta: unha fonte que non di que confirma non é unha cita, é unha ligazón.

O corpus histórico ten 144 fitos e 325 referencias, e cada referencia
debería levar tres cousas: a institución, o título do que se cita e o campo
`que_confirma`, que é o que fai que a cita se poida auditar sen ir abrila.
Ese último campo é o que permite comprobar que o texto non di máis do que
di a fonte, e é o que atopou os erros da auditoría do 7 de agosto de 2026
(o monumento de Carral, a escavación de Neixón).

Hoxe hai 73 referencias, en 23 fitos, que só levan a ligazón. Non se
inventan: encherías a man esixe ler cada fonte, e inventar un
`que_confirma` sería peor ca non telo, porque daría por auditada unha cita
que ninguén mirou.

Así que se miden, e non poden medrar. O teito vive en `fitos-fontes.teito`
e baixa cando alguén enche unha; se sobe, esta porta detén a construción.

    python scripts/fitos-fontes.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
FITOS = RAIZ / "data" / "historia" / "fitos.json"
TEITO = Path(__file__).with_suffix(".teito")


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    d = json.loads(FITOS.read_text(encoding="utf-8"))
    fitos = [f for p in d["periodos"] for f in p["fitos"]]

    total = 0
    mudas: list[tuple[str, str]] = []
    sen_fonte: list[str] = []
    for f in fitos:
        fontes = f.get("fontes") or []
        if not fontes:
            sen_fonte.append(f["titulo"])
        for fo in fontes:
            total += 1
            if not (fo.get("que_confirma") or "").strip():
                mudas.append((f["titulo"], fo.get("url") or "sen url"))

    print(f"  {len(fitos)} fitos · {total} referencias")
    if sen_fonte:
        print(f"\n  x {len(sen_fonte)} fitos SEN NINGUNHA FONTE:")
        for t in sen_fonte[:8]:
            print(f"      {t[:70]}")
        print("    Un fito sen fonte non se publica.")
        return 1
    print("  ✓ todos os fitos teñen polo menos unha fonte")

    afectados = len({t for t, _ in mudas})
    print(f"\n  {len(mudas)} referencias sen «que confirma», en {afectados} fitos")

    teito = int(TEITO.read_text(encoding="utf-8").strip()) if TEITO.exists() else len(mudas)
    if len(mudas) > teito:
        print(f"\n  x subiu de {teito} a {len(mudas)}. As novas levan ligazón "
              "pero non din que\n    sosteñen, así que ninguén pode comprobar "
              "que o texto non di de máis.")
        for t, u in mudas[:6]:
            print(f"      {t[:52]} · {u[:60]}")
        return 1
    if len(mudas) < teito:
        TEITO.write_text(f"{len(mudas)}\n", encoding="utf-8")
        print(f"  ✓ baixou de {teito} a {len(mudas)}: teito novo escrito")
    else:
        print("  ok non subiu, e por aquí non pode subir")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
