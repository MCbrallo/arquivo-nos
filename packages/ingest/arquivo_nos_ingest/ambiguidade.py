"""
Que nomes de concello son tamén outra cousa, medido e nun só sitio.

Isto naceu en `europeana.py` cando Lugo apareceu con 63.314 pezas —a
provincia, non a cidade—. Ao escribir a porta de asignacións descubriuse que
o mesmo problema levaba semanas nas capas máis vellas e ninguén o vira:

* **Ordes: 27.805 mencións na Gazeta.** O termo buscado é «Ordes» e casa con
  «órdenes». É un concello de 5.000 habitantes.
* **O Riós: 2.112.** Búscase «Riós» e casa con «ríos».
* **A Guarda: 12.943.** «guarda» é unha palabra corrente.
* **A Veiga: 6.501** e **Miño: 3.979**, que xa apareceran en Europeana.

A Gazeta tiña un aviso xenérico —«pode incluír homónimos»— ao pé da fonte.
Non serve de nada: quen abre a ficha de Ordes ve 27.805 e non ten maneira de
saber que non son súas. Un aviso que non está onde está o número non é un
aviso, é unha coartada.

**Tres probas, todas medidas contra datos que xa temos:**

1. **É o nome dunha provincia.** Lugo, Ourense, Pontevedra, A Coruña.
2. **É unha palabra corrente da paisaxe.** Cóntanse os topónimos da RAG de
   tipo auga, terra ou costa que levan ese nome como palabra enteira.
3. **O número non se sostén co tamaño do lugar.** Se un concello ten cen
   veces a mediana da súa capa e non está entre os quince máis poboados, ou
   é un homónimo ou é algo que hai que explicar. A Coruña con 10.802 é
   normal; Ordes con 27.805 non.

Ningunha descarta o dato: márcano. A ficha di por que vai alto e quen o le
xa sabe o que ten diante.
"""

from __future__ import annotations

import json
import re
import statistics
from collections import Counter
import pathlib
from pathlib import Path

PROVINCIAS = {"lugo", "ourense", "pontevedra", "a coruña", "coruña"}
LIMIAR_PAISAXE = 300
LIMIAR_DESPROPORCION = 100
TIPOS_PAISAXE = ("Augas", "Terras", "Accidentes costeiros")


# Como se le o reconto de cada capa. Vive AQUÍ e non no script porque a
# porta de asignacións e o marcador teñen que ler o mesmo número: cando cada
# un lía o seu, Marín saía como problema nunha e como normal na outra, e a
# discrepancia non era un dato, era un despiste.
LECTORES = {
    "gazeta.json": lambda v: max(v.get("n_hist", 0), v.get("n", 0)) if isinstance(v, dict) else 0,
    "memoria-resumo.json": lambda v: v if isinstance(v, int) else 0,
    "memoria-densidade.json": lambda v: v.get("total", 0) if isinstance(v, dict) else 0,
    "europeana.json": lambda v: v.get("n", 0) if isinstance(v, dict) else 0,
    "dog.json": lambda v: v.get("n", 0) if isinstance(v, dict) else 0,
}


def ler_reconto(ficheiro: str, valor) -> int:
    """O reconto dunha entrada, coa regra propia da súa capa se a ten."""
    if ficheiro in LECTORES:
        return int(LECTORES[ficheiro](valor) or 0)
    if isinstance(valor, (int, float)):
        return int(valor)
    if isinstance(valor, list):
        return len(valor)
    if isinstance(valor, dict):
        for k in ("n", "nadas", "obs", "total"):
            if isinstance(valor.get(k), (int, float)):
                return int(valor[k])
        return len(valor)
    return 0


def _sen_artigo(nome: str) -> str:
    return re.sub(r"^(a|o|as|os)\s+", "", nome.lower().strip())


def palabras_da_paisaxe(web: Path, nomes: list[str]) -> Counter:
    """Cantas veces é cada nome un río, unha terra ou un cabo.

    Búscase como palabra enteira: sen iso, «Cea» casa dentro de «Oceanía».
    """
    conta: Counter = Counter()
    patrons = {
        n: re.compile(r"(?<![\wáéíóúñ])" + re.escape(_sen_artigo(n)) + r"(?![\wáéíóúñ])")
        for n in nomes
    }
    # A toponimia vive fóra do servido (ver scripts/rutas.py). `web` pode
    # chegar como o resolvedor, que xa o sabe, ou como un Path pelado se
    # alguén chama esta función á man: contémplanse os dous.
    onde = web / "toponimia"
    if not onde.exists():
        onde = pathlib.Path(str(web)).parents[3] / "data" / "silver" / "toponimia"
    for f in onde.glob("*.geojson"):
        try:
            doc = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        for ft in doc["features"]:
            pr = ft["properties"]
            if pr.get("t") not in TIPOS_PAISAXE:
                continue
            t = (pr.get("n") or "").lower()
            for n, pat in patrons.items():
                if pat.search(t):
                    conta[n] += 1
    return conta


def poboacion(web: Path) -> dict[str, int]:
    """Última cifra de poboación por concello, do censo que xa temos."""
    try:
        d = json.loads((web / "censos.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    # A serie ven como listas paralelas de anos e cifras, e NON está ordenada
    # por ano: hai que emparellar e coller o máis recente con valor. Coller
    # `valores[-1]` daba cero concellos e facía que Vigo saíse marcado como
    # sospeitoso por ser grande, que era xusto o contrario do que se buscaba.
    saida = {}
    for ine, serie in d.get("series", {}).items():
        anos = serie.get("anos") or []
        mellor = None
        for campo in ("dereito", "feito"):
            for ano, val in zip(anos, serie.get(campo) or []):
                if isinstance(val, (int, float)) and isinstance(ano, int):
                    if mellor is None or ano > mellor[0]:
                        mellor = (ano, int(val))
        if mellor:
            saida[ine] = mellor[1]
    return saida


def marcar(web: Path, concellos: dict[str, str],
           recontos: dict[str, int] | None = None) -> dict[str, str]:
    """Que concellos van marcados e con que frase.

    `concellos` é ine → nome. `recontos` é opcional: se se pasa, engádese a
    terceira proba, a de desproporción, que precisa saber a mediana da capa.
    """
    nomes = list(concellos.values())
    paisaxe = palabras_da_paisaxe(web, nomes)
    pob = poboacion(web)
    grandes = {i for i, _ in sorted(pob.items(), key=lambda x: -x[1])[:15]}

    mediana = 0.0
    if recontos:
        vals = [v for v in recontos.values() if v > 0]
        mediana = statistics.median(vals) if vals else 0.0

    saida: dict[str, str] = {}
    for ine, nome in concellos.items():
        if _sen_artigo(nome) in PROVINCIAS:
            saida[ine] = "é tamén o nome da provincia"
        elif paisaxe[nome] >= LIMIAR_PAISAXE and (
            not recontos or recontos.get(ine, 0) > max(mediana * 3, 20)
        ):
            # Marcar «Laxe» por tres mencións sería ruído: a homonimia só
            # importa cando inflou algo.
            saida[ine] = (f"é tamén un nome corrente da paisaxe "
                          f"({paisaxe[nome]} topónimos)")
        elif (recontos and mediana > 0 and ine not in grandes
              and recontos.get(ine, 0) > mediana * LIMIAR_DESPROPORCION):
            veces = recontos[ine] / mediana
            # Coidado coa redacción: isto NON afirma que sexa un erro.
            # Mondoñedo foi capital de provincia ata 1833 e Mondariz vendeu
            # auga por media Europa; teñen rastro documental de sobra sen ser
            # homónimos de nada. A marca di que o número chama a atención e
            # por que, e deixa que quen lea xulgue.
            saida[ine] = (f"é un número moi alto para o tamaño do concello "
                          f"({veces:.0f} veces a mediana). Pode incluír "
                          f"homónimos, ou reflectir un pasado con máis peso "
                          f"do que di a poboación de hoxe")
    return saida
