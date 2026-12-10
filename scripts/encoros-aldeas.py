"""
Encoros e aldeas asolagadas: o que quedou baixo a auga, con nome e con ano.

na medida en que se pode pechar: o ano de posta en servizo dos
encoros non é un dato público estruturado, e recompilouse a man
de prensa e fontes locais, fila a fila e coas fontes citadas.

**A honestidade vai no dato, non ao pé.** Onde as fontes discrepan, a
discrepancia consérvase: Os Peares di 1955 aínda que galiciamaxica fala de
1947-1952, e así se amosa. Un ano en conflito ensinado como seguro sería
mentir con precisión.

Isto convirte unha capa de polígonos azuis noutra cousa: Portomarín non é un
encoro, é unha vila enteira trasladada pedra a pedra en 1963, e as 14 aldeas
de Belesar teñen nome.
"""

from __future__ import annotations

import csv
import json
import re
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
MANUAL = RAIZ / "data" / "manual"
sys.path.insert(0, str(RAIZ / "packages" / "ingest"))

from arquivo_nos_ingest.alias import ALIAS_CONCELLO, normalizar  # noqa: E402
from arquivo_nos_ingest.fontes import RexistroFontes, fonte_utilizable  # noqa: E402


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    rexistro = RexistroFontes.cargar()
    fonte_utilizable(rexistro["encoros-aldeas-manual"])

    idx = json.loads((WEB / "indice.json").read_text(encoding="utf-8"))
    concellos = {normalizar(e["n"]): e["ine"] for e in idx if e["tipo"] == "concello"}
    for alias, ine in ALIAS_CONCELLO.items():
        concellos.setdefault(alias, ine)

    with open(MANUAL / "encoros-aldeas-asolagadas.csv", encoding="utf-8") as f:
        filas = list(csv.DictReader(f, delimiter=";"))

    encoros, por_concello, sen_casar = [], {}, []
    for r in filas:
        aldeas = [a.strip() for a in (r["aldeas_asolagadas"] or "").split("|") if a.strip()]
        fontes = [x.strip() for x in (r["fontes"] or "").split("|") if x.strip()]
        # Se algunha fonte di outro ano, iso vai NO dato, non nunha nota ao
        # pé que ninguén le: «1955, aínda que galiciamaxica.eu di 1947-1952».
        discrepancias = [
            x for x in fontes
            if re.search(r"\(di[^)]*\d{4}", x) or re.search(r"\(.*\b19\d\d\b", x)
        ]
        caixa = {
            "n": r["encoro"],
            "rio": r["rio"] or None,
            "ano": int(r["ano"]) if (r["ano"] or "").isdigit() else None,
            "aldeas": aldeas,
            "fontes": fontes,
            "ano_en_dubida": discrepancias[0] if discrepancias else None,
        }
        ines = []
        for nome in (r["concellos_afectados"] or "").split("|"):
            nome = nome.strip()
            if not nome:
                continue
            ine = concellos.get(normalizar(nome))
            if ine:
                ines.append(ine)
            else:
                sen_casar.append(f"{nome} ({r['encoro']})")
        caixa["ines"] = ines
        encoros.append(caixa)
        for ine in ines:
            por_concello.setdefault(ine, []).append({
                "n": caixa["n"], "ano": caixa["ano"],
                "aldeas": aldeas, "dubida": caixa["ano_en_dubida"],
            })

    (WEB / "encoros-aldeas.json").write_text(json.dumps({
        "actualizado": "2026-07-30",
        "fonte": "Recompilación propia de prensa e fontes locais, "
                 "transcrita a man e coas fontes citadas fila a fila",
        "atribucion": "recompilación propia · fonte citada en cada encoro",
        "licenza": "feitos recompilados; sen uso comercial",
        "clase_evidencia": "recompilacion_verificable",
        "nota": "O ano de posta en servizo dos encoros NON é un dato público "
                "estruturado: isto vén de prensa e webs locais. Onde "
                "as fontes discrepan, a discrepancia amósase co dato.",
        "encoros": encoros,
        "por_concello": {k: v for k, v in sorted(por_concello.items())},
    }, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    n_aldeas = sum(len(e["aldeas"]) for e in encoros)
    print(f"  {len(encoros)} encoros · {len(por_concello)} concellos afectados · "
          f"{n_aldeas} aldeas asolagadas con nome · "
          f"{sum(1 for e in encoros if e['ano_en_dubida'])} anos en dúbida declarada")
    if sen_casar:
        print(f"  sen casar: {sen_casar}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
