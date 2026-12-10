"""
Levar os 122 fitos ao mapa: que concello viviu cada un.

O corpus histórico trae 241 mencións de lugar escritas por quen o
recolleu. Sen casalas cun concello, a historia é unha enciclopedia; con
elas, é territorio, que é do que vai este sitio.

## Como se casa, e sobre todo como NON

**222 das 241 casan exacto co nome oficial**, porque se
pediu usar o nome tal e como se usa oficialmente, e así se fixo. As 19
restantes mirouse unha a unha.

**Non se casa por subcadea.** Nunca. «Alfoz» está contido en «Foz», e ese é
o mesmo erro que custou retirar unha fonte enteira hai dous días: buscar un
topónimo dentro doutro texto non distingue o lugar do parecido. Aquí só hai
tres xeitos de casar, e os tres son exactos:

1. O nome tal cal.
2. O nome co artigo movido, porque o índice garda «O Porto do Son» e o
   corpus di «Porto do Son». Iso non é adiviñar: é a mesma cadea.
3. Unha táboa de alias **escrita a man despois de comprobar cada un**, para
   as formas que a xente usa e o índice non recolle.

O que non casa por ningún dos tres queda fóra e **cóntase co seu nome**, que
é como se sabe se a táboa hai que ampliala.

## E hai mencións que non son un concello, e está ben

«Provincia de Pontevedra» ou «Galicia» son lugares certos e non son
concellos. Non se forzan a ningún: contabilízanse á parte para que non
parezan un fallo de casamento cando son unha escala distinta.

Escribe o campo `por_concello` dentro de `historia.json`.
"""

from __future__ import annotations

import json
import re
import sys
import unicodedata
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

from rutas import Datos  # noqa: E402

WEB = Datos()

# Comprobados un a un contra o índice oficial o 2026-08-04. Cada liña é unha
# afirmación: «esta forma refírese a este concello e a ningún outro».
ALIAS = {
    "cangas": "Cangas de Morrazo",
    "a pastoriza": "Pastoriza",
    "alfoz": "Alfoz do Castrodouro",
    "o courel": "Folgoso do Courel",
    "courel": "Folgoso do Courel",
}

# Mencións que son certas e non son concellos. Non se casan, e non contan
# como fallo.
NON_SON_CONCELLO = re.compile(
    r"^(galicia|provincia d[eao].*|reino de galicia|noroeste.*|gallaecia)$", re.I)


def sa(t: str) -> str:
    t = "".join(c for c in unicodedata.normalize("NFKD", t or "")
                if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", t).lower().strip()


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ruta = WEB / "historia.json"
    if not ruta.exists():
        print("  x non hai historia.json")
        return 1
    d = json.loads(ruta.read_text(encoding="utf-8"))

    idx = json.loads((WEB / "indice.json").read_text(encoding="utf-8"))
    conc = {e["n"]: e["ine"] for e in idx if e.get("tipo") == "concello"}

    # Tres índices, os tres exactos.
    por_nome = {sa(k): v for k, v in conc.items()}
    sen_artigo = {sa(re.sub(r"^(A|O|As|Os)\s+", "", k)): v for k, v in conc.items()}
    por_alias = {k: conc[v] for k, v in ALIAS.items() if v in conc}
    alias_rotos = [f"{k} -> {v}" for k, v in ALIAS.items() if v not in conc]

    por_concello: dict[str, list] = {}
    casadas = outra_escala = 0
    sen_casar: dict[str, int] = {}

    for f in d["lista"]:
        for l in (f.get("lugares") or []):
            nome = (l.get("nome") or "").strip()
            if not nome:
                continue
            if NON_SON_CONCELLO.match(nome):
                outra_escala += 1
                continue
            k = sa(nome)
            ine = por_nome.get(k) or sen_artigo.get(k) or por_alias.get(k)
            if not ine:
                sen_casar[nome] = sen_casar.get(nome, 0) + 1
                continue
            casadas += 1
            por_concello.setdefault(ine, []).append({
                "ano": f["ano"], "ata": f.get("ata"),
                "titulo": f["titulo"],
                "que_queda": l.get("que_queda"),
                "periodo": f.get("periodo_nome"),
                "precision": f.get("precision"),
            })

    for v in por_concello.values():
        v.sort(key=lambda x: x["ano"])

    d["por_concello"] = por_concello
    d["lugares"] = {
        "mencions": casadas + outra_escala + sum(sen_casar.values()),
        "casadas": casadas,
        "outra_escala": outra_escala,
        "sen_casar": sen_casar,
        "concellos_con_historia": len(por_concello),
        "nota": "Cásase por nome exacto, polo nome co artigo movido, ou por "
                "unha táboa de alias comprobada a man. Nunca por parecido: "
                "«Alfoz» está contido en «Foz».",
    }
    ruta.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")),
                    encoding="utf-8")

    # E o índice por concello á parte.
    #
    # `historia.json` son 560 kB e fan falta para a superficie de lectura e
    # para a barra do tempo, que só existen en «A Nosa Historia». Pero o
    # bloque «o que pasou aquí» ábrese na ficha dun concello desde calquera
    # categoría, e non pode obrigar a baixar medio mega para amosar catro
    # liñas.
    (WEB / "historia-concellos.json").write_text(
        json.dumps({"por_concello": por_concello}, ensure_ascii=False,
                   separators=(",", ":")), encoding="utf-8")

    if alias_rotos:
        print(f"  x {len(alias_rotos)} alias apuntan a un concello que non existe:")
        for a in alias_rotos:
            print(f"      {a}")
        return 1

    print(f"  {casadas} mencións casadas cun concello, en "
          f"{len(por_concello)} concellos")
    print(f"  {outra_escala} son doutra escala (Galicia, unha provincia) e "
          f"non se forzan a ningún")
    if sen_casar:
        print(f"\n  {sum(sen_casar.values())} sen casar, e con que nome:")
        for k, v in sorted(sen_casar.items(), key=lambda x: -x[1]):
            print(f"      {v:>2}  {k}")
    top = sorted(por_concello.items(), key=lambda kv: -len(kv[1]))[:6]
    nomes = {v: k for k, v in conc.items()}
    print("\n  os concellos con máis historia recollida:")
    for ine, xs in top:
        print(f"      {nomes.get(ine, ine):<26} {len(xs)} fitos "
              f"({xs[0]['ano']} a {xs[-1]['ano']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
