"""
Medir cales dos nomes son tamén palabra corrente, en vez de supoñelo.

`marcar-ambiguos.py` marca polo tamaño da cifra: se un concello pequeno ten
mil veces a mediana, algo pasa. Iso vale como sospeita e non como proba, e
nunha lista feita así acaban caendo nomes que non teñen nada de ambiguo só
porque o concello saía moito no boletín.

Aquí pregúntaselle á fonte. O buscador do BOE admite frase entre comiñas, e
iso dá un discriminante limpo:

    termo solto   "de termo"   quedan
    Ordenes        27.807         447    1,6 %   ← palabra corrente
    Guardia        11.433         428    3,7 %   ← palabra corrente
    Bollo             102           4    3,9 %   ← palabra corrente
    Betanzos          329         255     78 %   ← nome de lugar
    Mondoñedo         298         251     84 %   ← nome de lugar
    Cambados          123          98     80 %   ← nome de lugar
    Noya              269         180     67 %   ← nome de lugar

Un topónimo aparece case sempre precedido de «de»: «Ayuntamiento **de**
Betanzos», «partido **de** Noya». Unha palabra corrente non: «Ayudante de
órdenes» casa, pero «las órdenes del Duque» non, e é a maioría.

**Non se usa para contar.** Eses 447 de Ordes seguen sendo case todos
«Ayudante de órdenes», porque o buscador ignora os acentos. Úsase só para
separar dous grupos: os nomes que se poden buscar e os que non.

Escribe `data/ambiguidade-medida.json`, que le `auditar-relevancia.py`.
Correr unha vez cada moito: os nomes históricos non cambian.
"""

from __future__ import annotations

import json
import re
import sys
import time
from pathlib import Path

import httpx

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
from rutas import Datos  # noqa: E402

WEB = Datos()
SAIDA = RAIZ / "data" / "ambiguidade-medida.json"
BUSCA = "https://www.boe.es/buscar/gazeta.php"
UA = ("ArquivoNos/0.1 (proxecto de memoria territorial de Galicia; "
      "contacto: https://arquivonos.com)")
PAUSA_S = 1.2

# Por debaixo disto, o termo casa case sempre sen o «de» diante, que é o que
# fai unha palabra corrente. Por riba, compórtase coma un topónimo.
LIMIAR = 0.25

RE_TOTAL = re.compile(r"Resultados\s+[\d.]+\s+a\s+[\d.]+\s+de\s+([\d.]+)")


def contar(c: httpx.Client, termo: str) -> int | None:
    r = c.get(BUSCA, params={
        "campo[1]": "TITULOS", "dato[1]": termo, "operador[1]": "and",
        "accion": "Buscar", "page_hits": 50,
    })
    if r.status_code != 200:
        return None
    texto = re.sub(r"<[^>]+>", " ", r.text)
    m = RE_TOTAL.search(texto)
    if m:
        return int(m.group(1).replace(".", ""))
    return 0 if "No se han encontrado" in texto else None


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    idx = json.loads((WEB / "indice.json").read_text(encoding="utf-8"))
    nomes = {e["ine"]: e["n"] for e in idx if e.get("tipo") == "concello"}

    # Só se miden os termos que de verdade se usaron para buscar.
    tarefas: list[tuple[str, str, str]] = []
    for ine in sorted(nomes):
        f = WEB / f"gazeta/{ine}.json"
        if not f.exists():
            continue
        d = json.loads(f.read_text(encoding="utf-8"))
        for h in (d.get("historicos") or []):
            t = (h.get("termo") or "").strip()
            if not t:
                continue
            # «Guardia, La» búscase como «Guardia»
            t = re.sub(r",\s*(la|el|los|las)$", "", t, flags=re.I).strip()
            tarefas.append((ine, nomes[ine], t))

    print(f"  {len(tarefas)} termos que medir, dúas consultas cada un "
          f"(~{len(tarefas) * 2 * PAUSA_S / 60:.0f} min)")

    saida: dict[str, dict] = {}
    if SAIDA.exists():
        saida = json.loads(SAIDA.read_text(encoding="utf-8")).get("termos", {})
        print(f"  {len(saida)} xa medidos, retómase")

    with httpx.Client(timeout=60.0, headers={"User-Agent": UA},
                      follow_redirects=True) as c:
        for i, (ine, nome, termo) in enumerate(tarefas, 1):
            if termo in saida:
                continue
            solto = contar(c, termo)
            time.sleep(PAUSA_S)
            frase = contar(c, f'"de {termo}"')
            time.sleep(PAUSA_S)
            if solto is None or frase is None or solto == 0:
                saida[termo] = {"solto": solto, "frase": frase, "razon": None}
            else:
                saida[termo] = {"solto": solto, "frase": frase,
                                "razon": round(frase / solto, 3)}
            if i % 25 == 0:
                SAIDA.parent.mkdir(parents=True, exist_ok=True)
                SAIDA.write_text(json.dumps({"limiar": LIMIAR, "termos": saida},
                                            ensure_ascii=False, indent=1),
                                 encoding="utf-8")
                print(f"    {i}/{len(tarefas)}…", flush=True)

    ambiguos = {t: v for t, v in saida.items()
                if v.get("razon") is not None and v["razon"] < LIMIAR}
    SAIDA.write_text(json.dumps({
        "nota": ("Por cada termo de busca: cantos documentos da Gazeta o "
                 "conteñen solto e cantos o conteñen precedido de «de». Un "
                 "topónimo mantén a maioría; unha palabra corrente pérdea. "
                 "Non serve para contar, só para separar."),
        "limiar": LIMIAR,
        "medidos": len(saida),
        "ambiguos": sorted(ambiguos),
        "termos": saida,
    }, ensure_ascii=False, indent=1), encoding="utf-8")

    print(f"\n  {len(saida)} termos medidos · {len(ambiguos)} son tamén "
          f"palabra corrente")
    for t, v in sorted(ambiguos.items(), key=lambda x: -(x[1]["solto"] or 0))[:14]:
        print(f"     {t:<24} {v['solto']:>8,} solto  →  {v['frase']:>6,} "
              f"con «de»   ({v['razon'] * 100:.0f} %)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
