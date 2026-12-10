"""
Os nomes das aldeas que quedaron sen ninguén, e as outras dúas perdas.

Isto vive nun ficheiro propio e non nun campo máis da tarxeta porque non
responde á mesma pregunta. A tarxeta di **que hai neste concello**. Isto di
**que deixou de haber en Galicia**, e iso lese de arriba a abaixo e enteiro,
non lugar por lugar.

## Por que nomes e non unha cifra

Está escrito no CSS de `.lista-baleiras` desde que se fixo, e segue sendo a
razón: **un reconto non se pode comprobar e non lle di nada a ninguén; un
nome si**, porque a xente recoñece os do seu sitio. «Mil oitocentas noventa
e tres aldeas baleiras» é unha estatística. «Fonte Sanguiñeira, Pena do
Corvo, A Ferreira» é outra cousa.

Así que a superficie son os 1.893 nomes, todos, cos seus concellos.

## As tres perdas que se poden medir

1. **As aldeas sen ninguén.** 1.893, e outras 1.123 cun só veciño, a 1 de
   xaneiro de 2024.
2. **As aldeas debaixo da auga.** As que os encoros cubriron, co nome do
   encoro e o ano.
3. **As parcelas.** 3.556.881 convertidas en 668.787 fincas pola
   concentración parcelaria. Non desapareceu a terra: desapareceu **como
   estaba repartida**, que era o que definía a paisaxe.

## O que NON se afirma

Non se di en que ano quedou baleira cada aldea, porque **non se sabe**: o
nomenclátor dá a poboación de hoxe, non a serie por entidade. Poderíase
insinuar e non se fai.

E non se contan as 7.873 entidades sen ficha no nomenclátor. Un cero que
quere dicir «non se sabe» xa custou unha vez dar 9.768 aldeas baleiras onde
hai 1.893 (ADR-0122, segunda maneira de mentir).

Escribe `apps/web/public/datos/o-que-xa-non-esta.json`.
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

# O nomenclátor garda os artigos ao final para poder ordenar: «Costa, A».
# Nunha lista de nomes para ler iso non vale.
ARTIGO_AO_FINAL = re.compile(r"^(.*), (O|A|Os|As)$")


def dereito(nome: str) -> str:
    m = ARTIGO_AO_FINAL.match((nome or "").strip())
    return f"{m.group(2)} {m.group(1)}" if m else (nome or "").strip()


def ler(nome: str):
    r = WEB / nome
    if not r.exists():
        raise SystemExit(f"  x falta {nome}: a cadea non correu enteira")
    return json.loads(r.read_text(encoding="utf-8"))


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")

    indice = ler("indice.json")
    nomes = {e["ine"]: e["n"] for e in indice if e.get("tipo") == "concello"}

    bal = ler("aldeas-baleiras.json")
    enc = ler("encoros-aldeas.json")
    con = ler("concentracion-resumo.json")

    # ── 1. As aldeas sen ninguén, todas, co seu concello ──────────────────
    aldeas: list[dict] = []
    dunha: list[dict] = []
    for ine, v in (bal.get("por_concello") or {}).items():
        c = nomes.get(ine)
        if not c:
            continue
        for n in (v.get("nomes") or []):
            aldeas.append({"n": dereito(n), "c": c, "ine": ine})
        for n in (v.get("nomes_dun") or []):
            dunha.append({"n": dereito(n), "c": c, "ine": ine})
    # Alfabético. Non por concello: quen le isto non busca o seu concello,
    # atópao. E se se ordenase por concello, os primeiros da lista serían
    # sempre os mesmos e o resto non se vería nunca.
    aldeas.sort(key=lambda x: (x["n"].lower(), x["c"]))
    dunha.sort(key=lambda x: (x["n"].lower(), x["c"]))

    # ── 2. As que están debaixo da auga ───────────────────────────────────
    #
    # As aldeas son do ENCORO e non do concello: a mesma lista aparece na
    # ficha de todos os que toca. Así que se xuntan por encoro e cóntanse
    # unha soa vez, que é o único xeito de non multiplicalas por catro.
    encoros: dict[str, dict] = {}
    for ine, zs in (enc.get("por_concello") or {}).items():
        for e in (zs or []):
            if not e.get("aldeas"):
                continue
            k = e["n"]
            r = encoros.setdefault(k, {"n": k, "ano": e.get("ano"),
                                       "aldeas": [], "concellos": set()})
            for a in e["aldeas"]:
                if a not in r["aldeas"]:
                    r["aldeas"].append(a)
            if nomes.get(ine):
                r["concellos"].add(nomes[ine])
    baixo_auga = sorted(
        ({"n": v["n"], "ano": v["ano"], "aldeas": v["aldeas"],
          "concellos": sorted(v["concellos"])} for v in encoros.values()),
        key=lambda x: (-len(x["aldeas"]), x["n"]))

    # ── 3. As parcelas ────────────────────────────────────────────────────
    antes = despois = 0
    zonas = 0
    for v in (con.get("por_concello") or {}).values():
        for z in (v.get("zonas") or []):
            a, d = z.get("parcs") or 0, z.get("fincas") or 0
            if a and d:
                antes += a
                despois += d
                zonas += 1

    saida = {
        "actualizado": bal.get("actualizado"),
        "ano": bal.get("ano"),
        "nota": "Os nomes son os do nomenclátor, co artigo posto dereito. Non "
                "se di en que ano quedou baleira cada unha porque non se "
                "sabe: o nomenclátor dá a poboación de hoxe, non a serie de "
                "cada entidade.",
        "nota_conta": "Cóntanse só as entidades que teñen ficha no "
                      "nomenclátor. As outras 7.873 son lugares que a "
                      "cartografía coñece e dos que non hai poboación, e un "
                      "cero que quere dicir «non se sabe» xa custou unha vez "
                      "dar 9.768 aldeas baleiras onde hai 1.893.",
        "baleiras": {
            "n": len(aldeas),
            "de": (bal.get("total") or {}).get("con_ficha"),
            "lista": aldeas,
        },
        "dun_veciño": {"n": len(dunha), "lista": dunha},
        "baixo_auga": {
            "encoros": len(baixo_auga),
            "aldeas": sum(len(e["aldeas"]) for e in baixo_auga),
            "lista": baixo_auga,
        },
        "parcelas": {
            "antes": antes, "despois": despois, "zonas": zonas,
            "nota": "A terra non desapareceu: desapareceu como estaba "
                    "repartida, que era o que definía a paisaxe.",
        },
    }
    (WEB / "o-que-xa-non-esta.json").write_text(
        json.dumps(saida, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8")

    print(f"  {len(aldeas):,} aldeas sen ninguén, con nome e concello")
    print(f"  {len(dunha):,} cun só veciño")
    print(f"  {saida['baixo_auga']['aldeas']} aldeas debaixo de "
          f"{len(baixo_auga)} encoros")
    print(f"  {antes:,} parcelas convertidas en {despois:,} fincas "
          f"en {zonas} zonas")
    if baixo_auga:
        print("\n  os encoros que máis cubriron:")
        for e in baixo_auga[:4]:
            print(f"      {e['n']:<22} {len(e['aldeas']):>3} aldeas"
                  + (f", {e['ano']}" if e["ano"] else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
