"""
Recalcula apps/web/public/datos/cifras.json contando os datos reais.

As cifras da pantalla de primeiro contacto son a primeira cousa que alguén
le de Arquivo Nós. Estaban escritas a man, e a man envellecen: cando as
lonxas pasaron de 59 a 65 a pantalla seguiu dicindo 59. Unha cifra que
mente na portada estraga a credibilidade de todo o que vén detrás (§3.1).

Así que non se escriben: cóntanse. Cada número deste ficheiro sae de abrir
o dato ao que se refire. Se un conector cambia o seu resultado, esta orde
faino visible; se se borra un ficheiro, isto peta en vez de mentir.

    python scripts/cifras.py
"""

from __future__ import annotations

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


def ler(nome: str):
    return json.loads((WEB / nome).read_text(encoding="utf-8"))


def feicions(nome: str) -> int:
    return len(ler(nome)["features"])


def suma_fragmentos(dir_: str, chave: str = "features") -> int:
    return sum(
        len(json.loads(p.read_text(encoding="utf-8"))[chave])
        for p in (WEB / dir_).glob("*.geojson")
    )


# Aquí había `epocas_da_liña_temporal()`, que contaba os pasos da barra de
# imaxe histórica lendo `lib/capas.ts`. Esa barra era da interface /classico,
# retirada o 1 de agosto de 2026 (ADR-0085), e o ficheiro do que lía xa non
# existe.
#
# A cifra saía en `cifras.json` e non a lía ninguén: era o reconto dun
# control borrado. Retírase en vez de arranxala, porque unha cifra que
# describe algo que xa non está non se pode arranxar, só se pode quitar.


def fondo_dixital_cosechado() -> int:
    """Rexistros baixados de Hispana, sumando todas as colleitas.

    O OAI-PMH é resumible: cada execución continúa onde quedou a anterior
    e deixa o seu propio manifesto. O total é a suma, non a última.
    """
    return sum(
        json.loads(m.read_text(encoding="utf-8"))["rexistros"]
        for m in (RAIZ / "data" / "bronze" / "hispana-oai").glob("*/manifesto.json")
    )


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")

    pesca = ler("pesca.json")
    patrimonio = ler("patrimonio.json")
    densidade = ler("memoria-densidade.json")["por_concello"]
    mapoteca = ler("mapoteca.json")

    cifras = {
        "concellos": feicions("concellos.geojson"),
        # ## Cantas parroquias ten Galicia
        #
        # Tres fontes oficiais e tres cifras: o IDEG 3.785, o Decreto
        # 27/2026 3.781 e o INE 3.772. Ata hoxe usábase a do IDEG sen dicir
        # cal era, e «Galicia ten 3.785 parroquias» é unha afirmación que a
        # norma non sostén.
        #
        # A canónica é a do **Decreto**, que é a norma, contada do seu propio
        # anexo por `scripts/nomenclator-decreto.py`. E ao seu carón vai
        # cantas se debuxan, que son as do IDEG e son unhas poucas máis: as
        # dúas cousas son certas e non son a mesma.
        "parroquias": ler("nomenclator.json")["parroquias"],
        "parroquias_debuxadas": suma_fragmentos("parroquias"),
        "entidades": len(ler("entidades-indice.json")),
        "toponimos": suma_fragmentos("toponimia"),
        "patrimonio": patrimonio["total"],
        # Cóntanse os que hai, non se le unha clave que xa non se escribe.
        # `patrimonio.ingerir` deixou de poñer `publicables` no seu día e
        # este script segue lendo o valor da última vez que si se escribiu:
        # o ficheiro do disco témolo bo por sorte, non por construción, e
        # reinxerir patrimonio rompería a cadea cun KeyError. Contar os
        # fragmentos que se serven dá o mesmo número e non depende de que
        # ninguén se lembre de manter unha clave.
        "patrimonio_publicable": suma_fragmentos("patrimonio"),
        "persoas": sum(
            v if isinstance(v, int) else (v.get("n") or 0)
            for v in ler("persoas-resumo.json")["por_concello"].values()
        ),
        "mapas": sum(len(c["mapas"]) for c in mapoteca["coleccions"]),
        "coleccions_mapas": len(mapoteca["coleccions"]),
        "seres": len(ler("bestiario.json")["seres"]),
        "bic": feicions("bic.geojson"),
        "museos": feicions("museos.geojson"),
        "ocultas": feicions("ocultas.geojson"),
        "senlleiras": feicions("senlleiras.geojson"),
        # O total de Galicia, non a suma dos 313 concellos: unha observación
        # nun linde responde ás consultas dos dous e a suma dá un 4 % de máis.
        # A advertencia estaba escrita no conector desde había meses, nun
        # bloque `if False:` que non se executaba nunca (ADR-0123).
        "observacions_natureza": (ler("natureza.json").get("total_galicia")
                                  or ler("natureza.json")["suma_concellos"]),
        "anos_de_clima": sum(len(e["serie"]) for e in ler("clima.json")["estacions"]),
        "vitimas_represion": ler("represion.json")["total_fichas"],
        "gravacions_orais": ler("oral.json")["total_fichas"],
        # Pezas de Galiciana e da prensa histórica que nomean un concello. Non
        # é o tamaño do fondo (570.387): é o que ten nome de lugar no título.
        "denominacions_orixe": ler("gastronomia.json")["denominacions"],
        "aldeas_asolagadas": sum(
            len(e["aldeas"]) for e in ler("encoros-aldeas.json")["encoros"]
        ),
        "pezas_dixitais": sum(
            v["n"] for v in ler("europeana.json")["por_concello"].values()
        ),
        "imaxes": sum(
            (v or {}).get("n", 0)
            for v in ler("imaxes-resumo.json")["por_concello"].values()
        ),
        "lumes_oficiais": feicions("lume.geojson"),
        "lumes_satelite": feicions("lume-effis.geojson"),
        "gazeta": sum(v.get("gaz", 0) for v in densidade.values()),
        "fondo": fondo_dixital_cosechado(),
        "lonxas": feicions("lonxas.geojson"),
        "anos_pesca": len(pesca["anos"]),
    }

    antigas = {}
    ruta = WEB / "cifras.json"
    if ruta.exists():
        antigas = json.loads(ruta.read_text(encoding="utf-8"))
    ruta.write_text(json.dumps(cifras, ensure_ascii=False), encoding="utf-8")

    for k, v in cifras.items():
        vello = antigas.get(k)
        marca = "" if vello == v else (f"   ← era {vello:,}" if isinstance(vello, int) else "   ← nova")
        print(f"  {k:22} {v:>9,}{marca}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
