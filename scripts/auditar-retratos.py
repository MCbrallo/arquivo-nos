"""
Cantos retratos históricos están no concello equivocado.

Isto naceu de catro exemplos que se viron na pantalla:

  Quiroga (Lugo)          «La Coruña. Santa Cruz. Castillo de Quiroga»
  Laxe (A Coruña)         «Vigo. Continental Hôtel, Mercado de la Laje»
  As Pontes (A Coruña)    «Grandes festas en Codesido, Vilalba»

Os tres son o mesmo fallo, e non é un fallo de datos: é o método. As pezas
de Europeana pídense así:

    query = f'title:"{nome}" AND {FONDOS}'

É dicir, **búscase o nome do concello dentro do título**. Un castelo que se
chama Quiroga e está en Santa Cruz casa con Quiroga. Un mercado da Laxe que
está en Vigo casa con Laxe. E o que non casa por nada aparece igual porque
Europeana relaxa a frase entre comiñas.

**Este proxecto xa retirou un bloque enteiro por isto** (ADR-0126, a
investigación publicada: o 84 % das coincidencias non nomeaba nin Galicia
nin o concello). A lección non se propagou ao bloque de ao lado.

## Como se mide

Un título é sospeitoso se **nomea un concello ou unha provincia distinta**
de aquel ao que se lle asignou. Non é unha heurística fina: é a comprobación
mínima que calquera faría lendo. Se o título di «Vigo» e o retrato está en
Laxe, algo vai mal, e non fai falta saber nada máis.

Non se usa a coincidencia por substring para detectar isto: «Foz» está
dentro de «Fozara» e «Cee» dentro de «Cerceda». Compróbase o nome como
palabra enteira, coas dúas grafías (galega e castelá) das que se saiba.

Non escribe nada. Só conta e ensina.
"""

from __future__ import annotations

import json
import re
import sys
import unicodedata
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
from rutas import Datos  # noqa: E402

WEB = Datos()

PROVINCIAS = {
    "15": ["a coruña", "la coruña", "coruña"],
    "27": ["lugo"],
    "32": ["ourense", "orense"],
    "36": ["pontevedra"],
}

# As grafías castelás que se usaban nos fondos antigos e que non se poden
# deducir do nome galego.
CASTELAN = {
    "laxe": "laje", "sanxenxo": "sangenjo", "a guarda": "la guardia",
    "o grove": "el grove", "ribeira": "riveira", "muxía": "mugía",
    "cangas": "cangas", "xove": "jove", "baiona": "bayona",
    "vilagarcía de arousa": "villagarcía de arosa", "poio": "poyo",
    "teo": "teo", "cee": "cee", "noia": "noya", "muros": "muros",
}


def chan(s: str) -> str:
    s = unicodedata.normalize("NFD", (s or "").lower())
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def nomea(texto: str, nome: str) -> bool:
    """Se o texto nomea este lugar como palabra, non como anaco doutra.

    «Foz» está dentro de «Fozara» e «Cee» dentro de «Cerceda»: buscar por
    substring daría o concello equivocado, que é o erro que se está a medir.
    """
    return re.search(rf"(?<![\w]){re.escape(chan(nome))}(?![\w])",
                     chan(texto)) is not None


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    idx = json.loads((WEB / "indice.json").read_text(encoding="utf-8"))
    nomes = {e["ine"]: e["n"] for e in idx if e["tipo"] == "concello"}

    ruta = WEB / "europeana-imaxes.json"
    if not ruta.exists():
        print("  x non hai europeana-imaxes.json")
        return 1
    d = json.loads(ruta.read_text(encoding="utf-8")).get("por_concello", {})

    total = sospeitosas = sen_nomear = 0
    exemplos: list[tuple[str, str, str]] = []
    por_concello: Counter[str] = Counter()

    for ine, bloque in d.items():
        meu = nomes.get(ine)
        if not meu:
            continue
        meus_nomes = [meu] + ([CASTELAN[chan(meu)]] if chan(meu) in CASTELAN else [])
        # Un concello non se acusa a si mesmo: quítanse os alleos que
        # conteñan o propio nome.
        alleos = [(o, n) for o, n in nomes.items()
                  if o != ine and not any(nomea(n, m) for m in meus_nomes)
                  and not any(nomea(m, n) for m in meus_nomes)]

        for p in (bloque.get("pezas") or []):
            t = p.get("t") or ""
            total += 1
            # 1. Nomea o seu propio concello?
            propio = any(nomea(t, m) for m in meus_nomes)
            # 2. Nomea outro concello galego?
            outro = next((n for _, n in alleos if nomea(t, n)), None)
            # 3. Nomea outra provincia?
            miña = PROVINCIAS.get(ine[:2], [])
            outra_prov = next(
                (v for k, vs in PROVINCIAS.items() if k != ine[:2]
                 for v in vs if nomea(t, v) and not any(nomea(t, m) for m in miña)),
                None)

            if outro or outra_prov:
                sospeitosas += 1
                por_concello[meu] += 1
                if len(exemplos) < 22:
                    exemplos.append((meu, outro or outra_prov or "", t[:78]))
            elif not propio:
                sen_nomear += 1

    print(f"  {total:,} pezas servidas en {len(d)} concellos\n")
    print(f"  {sospeitosas:,} nomean OUTRO concello ou outra provincia "
          f"({sospeitosas * 100 // max(1, total)} %)")
    print(f"  {sen_nomear:,} non nomean o seu propio concello "
          f"({sen_nomear * 100 // max(1, total)} %)")
    print(f"  {total - sospeitosas - sen_nomear:,} nomean o seu concello e "
          f"ningún outro\n")

    if not sospeitosas and not sen_nomear:
        print("  ok cada retrato nomea o seu concello e ningún outro")
        return 0

    if por_concello:
        print("  Os concellos que máis pezas alleas levan:")
        for nome, n in por_concello.most_common(10):
            print(f"      {n:>4}  {nome}")

    if exemplos:
        print("\n  Exemplos:")
        for meu, outro, t in exemplos:
            print(f"      {meu:<26} di «{outro}»")
            print(f"      {'':<26} {t}")

    print("\n    Un título non é un lugar. Se o título di «Vigo» e o retrato")
    print("    está en Laxe, algo vai mal, e non fai falta saber nada máis")
    print("    para velo. A regra vive en `auditar-relevancia.py`.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
