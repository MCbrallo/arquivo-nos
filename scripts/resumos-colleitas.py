"""
Resumos lixeiros das colleitas pesadas: o que a ficha le de verdade.

`dog.json` e `represion-crmh.json` levan dentro o seu estado de reanudación
—os días enteiros, as fichas unha a unha— porque unha colleita de dez horas
ten que poder retomarse. Iso son megas que o navegador NON debe cargar para
pintar tres liñas nunha ficha. Isto destila o `por_concello` e os metadatos
a dous ficheiros pequenos, que son os que a interface pide.

E aquí vive a honestidade do parcial: mentres a colleita non remata, o
resumo di ATA ONDE chega —«cobre do 2023-04-12 ao 2026-07-30»— e no caso da
CRMH dise cantas fichas van de cantas. Un reconto parcial presentado como
total é unha mentira con números.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
# ── onde vive cada cousa ─────────────────────────────────────────────────
# `WEB / "toponimia"` non devolve o mesmo ca `WEB / "figuras"`: os tres
# grandes viven fóra do que se serve (ver scripts/rutas.py). Isto resólvese
# aquí para que ningún dos cen sitios que usan `WEB / algo` teña que sabelo.
sys.path.insert(0, str(RAIZ / "scripts"))
from rutas import Datos  # noqa: E402
WEB = Datos()

CRMH_TOTAL = 19041


def _data_iso(aaaammdd: str | None) -> str | None:
    if not aaaammdd or len(aaaammdd) != 8:
        return aaaammdd
    return f"{aaaammdd[:4]}-{aaaammdd[4:6]}-{aaaammdd[6:]}"


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")

    # --- DOG ---------------------------------------------------------------
    ruta = WEB / "dog.json"
    if ruta.exists():
        d = json.loads(ruta.read_text(encoding="utf-8"))
        dias = d.get("_dias", {})
        (WEB / "dog-resumo.json").write_text(json.dumps({
            "actualizado": d.get("actualizado"),
            "fonte": d.get("fonte"),
            "atribucion": d.get("atribucion"),
            "url_fonte": d.get("url_fonte"),
            "licenza": d.get("licenza"),
            "nota": d.get("nota"),
            "dende": _data_iso(min(dias)) if dias else None,
            "ata": _data_iso(max(dias)) if dias else None,
            "dias": len(dias),
            "documentos": d.get("documentos", 0),
            "ambiguos": d.get("ambiguos", {}),
            "por_concello": d.get("por_concello", {}),
        }, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(f"  dog-resumo: {len(d.get('por_concello', {}))} concellos · "
              f"{_data_iso(min(dias)) if dias else '—'} → {_data_iso(max(dias)) if dias else '—'}")

    # --- CRMH --------------------------------------------------------------
    ruta = WEB / "represion-crmh.json"
    if ruta.exists():
        d = json.loads(ruta.read_text(encoding="utf-8"))
        completa = d.get("total_fichas", 0) >= CRMH_TOTAL - 100
        (WEB / "represion-crmh-resumo.json").write_text(json.dumps({
            "actualizado": d.get("actualizado"),
            "fonte": d.get("fonte"),
            "atribucion": d.get("atribucion"),
            "url_fonte": d.get("url_fonte"),
            "licenza": d.get("licenza"),
            "nota": d.get("nota"),
            "nota_solapamento": d.get("nota_solapamento"),
            "fichas": d.get("total_fichas", 0),
            "de": CRMH_TOTAL,
            # A ficha só amosa esta fonte cando a colleita rematou: un reconto
            # parcial de vítimas presentado como total sería indecente.
            "completa": completa,
            "por_concello": d.get("por_concello", {}),
        }, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        print(f"  represion-crmh-resumo: {d.get('total_fichas', 0):,} de "
              f"{CRMH_TOTAL:,} · {'completa' if completa else 'EN CURSO'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
