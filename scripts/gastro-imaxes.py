"""
Unha foto para cada denominación de orixe, con licenza comprobada.

## Como se escolle, e por que non se busca

A tentación era buscar o nome en Commons e coller a primeira imaxe. Xa se
probou nesta casa, coas imaxes dos fitos históricos, e o resultado foi
Fidel Castro ilustrando os castros. Un buscador devolve o que se lle
PARECE ao texto, e o parecido textual non é o mesmo ca o parecido real.

Aquí vaise pola CATEGORÍA. Unha imaxe que está en «Category:Queso de
Tetilla» está aí porque alguén que subiu a foto declarou que iso é o que
hai nela. Non é infalible, pero é unha afirmación de alguén sobre o
contido e non unha coincidencia de letras. As categorías escríbense a man
neste ficheiro, unha por denominación, porque son trinta e seis e porque
adiviñalas automaticamente sería volver ao problema de antes.

## A licenza

Pídese ficheiro a ficheiro con `extmetadata`, e só entran as libres. Unha
foto sen licenza clara non se serve, aínda que sexa a mellor: o resto do
atlas non se permite afirmar sen fonte e as fotos non van ser a excepción.
De cada unha gárdase o autor e a licenza, que é o que hai que amosar.

## O que este script NON garante

Que a foto sexa bonita nin que sexa a mellor. Garante que alguén dixo que
é do que dicimos que é, e que se pode publicar dicindo de quen é.

    python scripts/gastro-imaxes.py            # colleita
    python scripts/gastro-imaxes.py --listar   # só ver o que hai
"""

from __future__ import annotations

import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

from rutas import Datos  # noqa: E402

WEB = Datos()
SAIDA = WEB / "gastro-imaxes.json"
BRONZE = RAIZ / "data" / "bronze" / "commons-gastro"
API = "https://commons.wikimedia.org/w/api.php"
UA = ("arquivo-nos/1.0 (atlas de memoria territorial; "
      "https://arquivonos.com)")

# As licenzas que se poden servir. O resto queda fóra, incluído «fair use»
# e as que non declaran nada.
LIBRES = ("cc0", "cc-zero", "public domain", "pd", "cc by", "cc-by",
          "cc by-sa", "cc-by-sa")

# O que non é o produto aínda que leve o seu nome. Un cartel da festa do
# lacón non é lacón: é un cartel. Foi entrando un por un ata que se
# xuntaron abondos para facer lista.
BLOQUEO = ("cartel", "festa d", "fiesta d", "festival", "logo", "escudo",
           "mapa", "map of", "señal", "sinal", "placa", "menú", "menu",
           "restaurant", "cartaz")

# A categoría de Commons de cada denominación, e a palabra que ten que
# aparecer no nome do ficheiro ou na categoría para que a foto entre.
#
# A guarda da palabra non é redundante coa categoría, e a primeira volta
# demostrouno: «Category:Cebreiro cheese» non existía, caeuse a
# «Cebreiro» e a foto que saíu era a ALDEA do Cebreiro. Tres pementos
# galegos ilustráronse cunha planta de Bengala Occidental, e cinco viños
# da terra compartiron unha viña de areais que non é de Galicia.
#
# Onde non hai categoría propia e específica non se pon nada. Ilustrar o
# queixo do Cebreiro cunha foto do pobo do Cebreiro é peor ca non
# ilustralo: é dicir que iso é o queixo.
CATEGORIAS: dict[str, tuple[list[str], list[str]]] = {
    "Queixo Tetilla / Queso Tetilla": (["Tetilla cheese"], ["tetilla"]),
    # Esixe a palabra do produto e non a do concello: «Arzúa 05-01.JPG» é
    # unha foto da vila, e a vila non é o queixo.
    "Arzúa-Ulloa": (["Arzúa-Ulloa cheese", "Arzúa-Ulloa"],
                    ["cheese", "queixo", "queso"]),
    "San Simón da Costa": (["San Simón da Costa cheese"], ["san simón", "san simon"]),
    "Cebreiro": (["Cebreiro cheese"], ["cheese", "queixo", "queso"]),
    "Ternera Gallega": (["Rubia Gallega"], ["rubia", "vaca", "cow", "cattle"]),
    "Vaca Galega-Boi Galego / Vaca Gallega-Buey Gallego":
        (["Rubia Gallega"], ["rubia", "vaca", "cow", "cattle", "boi", "buey"]),
    "Lacón Gallego": (["Lacón"], ["lacón", "lacon"]),   # co bloqueo de carteis
    "Capón de Vilalba": (["Capón de Vilalba"], ["capón", "capon"]),
    "Castaña de Galicia": (["Castanea sativa in Galicia (Spain)",
                            "Chestnuts of Spain"],
                           ["castaña", "castana", "souto", "castiñeiro"]),
    "Grelos de Galicia": (["Grelos"], ["grelo"]),
    "Faba de Lourenzá": (["Faba de Lourenzá"], ["faba", "lourenzá", "lourenza"]),
    "Pan de Cea": (["Pan de Cea"], ["pan de cea", "cea"]),
    "Tarta de Santiago": (["Tarta de Santiago"], ["tarta"]),
    # Os mexillóns de Galicia críanse en batea, e o mexillón atlántico
    # dáse en medio mundo: sen atar á batea ou á especie saía unha foto
    # de mexillóns de Sudáfrica.
    "Mexillón de Galicia / Mejillón de Galicia":
        # Só a especie. Con «batea» entrou unha batea do Ecuador, que
        # alí é outra cousa: a palabra viaxa e o produto non.
        (["Mytilus galloprovincialis"], ["galloprovincialis", "mytilus"]),
    "Pemento de Herbón": (["Pimientos de Padrón"],
                          ["padrón", "padron", "pimiento", "pemento"]),
    "Pemento do Couto": (["Pimientos de Padrón"],
                         ["padrón", "padron", "pimiento", "pemento"]),
    "Rías Baixas": (["Albariño"], ["albariño", "albarino"]),
    "Ribeira Sacra": (["Ribeira Sacra vineyards", "Socalcos da Ribeira Sacra"],
                      ["viñedo", "vineyard", "viña", "socalco", "bancal"]),
    "Orujo de Galicia / Augardente de Galicia": (["Orujo"], ["orujo", "augardente", "aguardiente"]),
    "Aguardiente de Hierbas de Galicia / Augardente de Herbas de Galicia":
        (["Orujo"], ["hierbas", "herbas"]),
    "Licor de Hierbas de Galicia / Licor de Herbas de Galicia":
        (["Orujo"], ["hierbas", "herbas", "licor"]),
    "Licor Café de Galicia": (["Orujo"], ["licor café", "licor cafe"]),
}



def _pedir(params: dict) -> dict:
    params = {**params, "format": "json", "formatversion": "2"}
    u = f"{API}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(u, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=45) as r:
        return json.loads(r.read().decode("utf-8"))


def ficheiros_da_categoria(cat: str, tope: int = 24) -> list[str]:
    d = _pedir({"action": "query", "list": "categorymembers",
                "cmtitle": f"Category:{cat}", "cmtype": "file",
                "cmlimit": str(tope)})
    return [m["title"] for m in d.get("query", {}).get("categorymembers", [])]


def info(titulo: str) -> dict | None:
    """Licenza, autor e URL. Sen licenza libre, non hai imaxe."""
    d = _pedir({"action": "query", "titles": titulo, "prop": "imageinfo",
                "iiprop": "url|extmetadata|mime|size",
                "iiurlwidth": "900"})
    px = d.get("query", {}).get("pages", [])
    if not px or "imageinfo" not in px[0]:
        return None
    ii = px[0]["imageinfo"][0]
    if not str(ii.get("mime", "")).startswith("image/"):
        return None
    # Nin SVG nin debuxos: aquí quérense fotografías.
    if ii.get("mime") in ("image/svg+xml",):
        return None
    if (ii.get("width") or 0) < 640:
        return None
    meta = ii.get("extmetadata", {})
    lic = (meta.get("LicenseShortName", {}).get("value") or "").strip()
    if not any(lic.lower().startswith(x) for x in LIBRES):
        return None
    autor = (meta.get("Artist", {}).get("value") or "").strip()
    import re
    autor = re.sub(r"<[^>]+>", "", autor).strip() or "autoría non declarada"
    # A API de Commons devolve o URL da miniatura cun rabo de seguimento
    # (`utm_source`, `utm_campaign`, `utm_content`). Non fai falta para
    # nada e a porta `orfos.py` rexéitao con razón: un dato servido non
    # leva parámetros de medición de ninguén dentro.
    return {
        "f": titulo.removeprefix("File:"),
        "u": ii["thumburl"].split("?")[0],
        "paxina": ii.get("descriptionurl", "").split("?")[0],
        "autor": autor[:80],
        "licenza": lic[:40],
        "ancho": ii.get("thumbwidth"), "alto": ii.get("thumbheight"),
    }


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if "--listar" in sys.argv:
        if SAIDA.exists():
            d = json.loads(SAIDA.read_text(encoding="utf-8"))
            for k, v in sorted(d["imaxes"].items()):
                print(f"  {k[:38]:40s} {v['licenza'][:18]:20s} {v['f'][:44]}")
            print(f"\n  {len(d['imaxes'])} de {len(CATEGORIAS)}")
        return 0

    BRONZE.mkdir(parents=True, exist_ok=True)
    imaxes: dict[str, dict] = {}
    sen: list[str] = []
    vistas: set[str] = set()
    for nome, (cats, chaves) in CATEGORIAS.items():
        posta = None
        for cat in cats:
            try:
                titulos = ficheiros_da_categoria(cat)
            except Exception as e:  # noqa: BLE001
                print(f"    x {cat}: {type(e).__name__}", flush=True)
                continue
            for t in titulos:
                # A palabra búscase NO NOME DO FICHEIRO e non na
                # categoría. Coa categoría dentro a guarda non gardaba
                # nada, porque a categoría contén sempre a palabra: así
                # entrou «Bar Sanín, no Orzán» como queixo Tetilla, por
                # estar nesa categoría. O nome do ficheiro é o que
                # escribiu quen subiu a foto sobre a foto.
                baixo = t.lower()
                if any(x in baixo for x in BLOQUEO):
                    continue
                # E a foto non se pode repetir: cinco denominacións coa
                # mesma viña non ilustran cinco denominacións, ilustran
                # unha e mentan catro.
                if not any(k in baixo for k in chaves):
                    continue
                if t in vistas:
                    continue
                try:
                    i = info(t)
                except Exception:  # noqa: BLE001
                    continue
                time.sleep(0.12)
                if i:
                    vistas.add(t)
                    posta = i | {"categoria": cat}
                    break
            if posta:
                break
        if posta:
            imaxes[nome] = posta
            print(f"  ✓ {nome[:44]:46s} {posta['licenza'][:16]:18s} "
                  f"{posta['f'][:38]}", flush=True)
        else:
            sen.append(nome)
            print(f"  · {nome[:44]:46s} sen imaxe libre", flush=True)

    SAIDA.write_text(json.dumps({
        "actualizado": __import__("datetime").date.today().isoformat(),
        "fonte": "Wikimedia Commons",
        "atribucion": "Wikimedia Commons · cada imaxe coa súa licenza e autoría",
        "nota": "Escóllese por categoría e non por busca de texto, e cada "
                "ficheiro trae a licenza que Commons declara para el. As "
                "denominacións sen imaxe libre dinse, non se ilustran con "
                "algo parecido.",
        "sen_imaxe": sorted(sen),
        "imaxes": imaxes,
    }, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"\n  {len(imaxes)} imaxes · {len(sen)} sen · → {SAIDA.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
