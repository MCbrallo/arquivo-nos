"""
Os seres da mitoloxía galega, coa súa historia e a súa fonte.

A lente das lendas debuxaba topónimos (a Cova da Moura, o Pozo do Demo)
pero non contaba NADA do ser que lles dá nome. Agora premer
unha lenda abre todo o que hai sobre esa criatura: quen é, que fai, onde
se aparece, as historias que se contan.

## De onde sae, e de onde NON

Da Galipedia, a Wikipedia en galego, artigo a artigo. É a única fonte
aberta con corpus mitolóxico galego reutilizable: CC BY-SA 4.0, que esixe
atribución e compartir igual, e cúmprense as dúas (cada ser liga ao seu
artigo e o ficheiro declara a licenza).

Galicia Encantada, que sería a fonte soñada, está BLOQUEADA desde o
primeiro día: non declara licenza ningunha, e o que non declara
licenza non se colle. A porta é a mesma para o bonito ca para o feo.

## O que se garda de cada ser

O texto do artigo enteiro ata as seccións de aparello (Véxase tamén,
Notas, Bibliografía quedan fóra), partido en parágrafos. A imaxe
principal se a ten E se Commons confirma que a súa licenza é libre, coa
mesma comprobación de sempre. E as clases de topónimo asociadas, para que
o ser e a súa pegada no mapa se abran un ao outro.

A Santa Compaña non ten capa de topónimos e dise no propio dato: o seu
sitio é o relato, non un punto inventado no mapa.
"""

from __future__ import annotations

import datetime as dt
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
SAIDA = RAIZ / "apps" / "web" / "public" / "datos" / "lendas-seres.json"

UA = ("ArquivoNos/0.1 (proxecto de memoria territorial de Galicia; "
      "contacto: https://arquivonos.com)")
GALIPEDIA = "https://gl.wikipedia.org/w/api.php"
COMMONS = "https://commons.wikimedia.org/w/api.php"

LIBRES = ("cc0", "cc by", "cc-by", "public domain", "dominio p",
          "pd-", "attribution", "cc sa", "cc-sa", "cc by-sa", "cc-by-sa")
PROHIBIDAS = ("nd", "no derivat", "sen obra derivada")

# id, candidatos de artigo (próbanse en orde), clases de topónimo asociadas
SERES: list[tuple[str, list[str], list[str]]] = [
    ("compana", ["Santa Compaña", "Estadea"], []),
    ("moura", ["Moura (mitoloxía galega)", "Moura (mitoloxía)", "Moura"], ["moura"]),
    ("mouro", ["Mouro (mitoloxía)", "Mouros encantados", "Mouro"], ["tesouro"]),
    ("meiga", ["Meiga", "Bruxaría en Galicia", "Bruxa"], ["meiga"]),
    ("trasno", ["Trasno"], ["encanto"]),
    ("lobishome", ["Lobishome", "Home lobo"], ["lobo"]),
    ("demo", ["Demo na cultura galega", "Demo"], ["demo", "inferno"]),
    ("mamoa", ["Mámoa"], ["mamoa"]),
    ("urco", ["Urco"], []),
    ("nubeiro", ["Nubeiro", "Tronante"], []),
    ("serea", ["Maruxaina", "Serea (mitoloxía)", "Serea"], []),
    ("biosbardo", ["Biosbardo", "Biosbardos"], []),
    ("sacauntos", ["Sacaúntos", "Home do unto", "Home do saco"], []),
    ("tardo", ["Tardo (mitoloxía)", "Tardo", "Pesadelo (mitoloxía)"], []),
    ("teixido", ["San Andrés de Teixido", "Santo André de Teixido"], []),
]

# Onde remata o relato e empeza o aparello do artigo.
FIN = re.compile(r"==\s*(Véxase tamén|Notas|Bibliografía|Referencias|"
                 r"Ligazóns externas)", re.I)


def _pedir(url: str, params: dict) -> dict:
    q = urllib.parse.urlencode(params)
    pedido = urllib.request.Request(f"{url}?{q}", headers={"User-Agent": UA})
    with urllib.request.urlopen(pedido, timeout=60) as r:
        return json.loads(r.read())


def _licenza_libre(lic: str) -> bool:
    c = lic.lower()
    if any(p in c for p in PROHIBIDAS):
        return False
    return any(p in c for p in LIBRES)


def _limpar(p: str) -> str:
    """O texto le coma prosa, non coma wiki.

    Os extractos traen notación de lingüista («*mrwo> *marwo», coas
    estreliñas das formas reconstruídas) e espazos duros. Na pantalla do
    atlas iso lese como un erro de redacción, así que as estreliñas caen e
    a derivación dise cunha frecha, que é o mesmo dito en limpo."""
    p = p.replace(" ", " ")
    p = re.sub(r"\*+", "", p)
    p = re.sub(r"(\S)>\s*", r"\1 → ", p)
    p = re.sub(r"\s{2,}", " ", p)
    # As marcas de mantemento da propia wiki non son contido.
    # «[Cómpre referencia]» é a Wikipedia avisando de que esa frase
    # non está referenciada: imprimilo tal cal nun atlas que presume
    # de comprobar as cousas é o peor dos dous mundos. E «(Véxase o
    # apartado X neste artigo)» remite a un apartado que aquí non hai.
    p = re.sub(r"\[\s*[Cc]ómpre referencia\s*\]", "", p)
    p = re.sub(r"\(\s*[Vv][ée]xase[^)]{0,90}neste artigo\s*\)", "", p)
    p = re.sub(r",{2,}", ",", p)
    # «no o illote», tal cal na fonte. Non é interpretación nosa
    # arranxar unha concordancia rota: é copiar ben.
    p = p.replace("no o illote", "no illote")
    p = re.sub(r"\s+([,.;:])", r"\1", p)
    p = re.sub(r"\s{2,}", " ", p)
    return p.strip()


# Un parágrafo que remata en dous puntos está anunciando unha cita, e a cita
# queda fóra do extracto: o lector recibe a pregunta sen a resposta
# («preguntoulle este:») ou o anuncio dun encantamento sen o encantamento. E o
# aviso de desambiguación da cabeceira non é contido: o Trasno abría cunha
# remisión a un proxecto de tradución de software libre.
def _serve(p: str) -> bool:
    if p.startswith(("Para o artigo sobre", "Véxase", "Vexa tamén")):
        return False
    if p.rstrip().endswith(":"):
        return False
    return len(p) > 60


def artigo_de(candidatos: list[str]) -> dict | None:
    for titulo in candidatos:
        try:
            d = _pedir(GALIPEDIA, {
                "action": "query", "prop": "extracts|pageimages",
                "explaintext": 1, "redirects": 1, "piprop": "name",
                "titles": titulo, "format": "json"})
        except Exception:
            continue
        for pax in d.get("query", {}).get("pages", {}).values():
            texto = pax.get("extract") or ""
            if len(texto) < 400:
                continue
            corte = FIN.search(texto)
            if corte:
                texto = texto[:corte.start()]
            # Fóra os títulos de sección: o relato le seguido.
            texto = re.sub(r"^=+[^=\n]+=+\s*$", "", texto, flags=re.M)
            cru = texto.splitlines()
            paragrafos = [q for q in (_limpar(p) for p in cru)
                          if _serve(q)][:10]
            return {"titulo": pax.get("title") or titulo,
                    "paragrafos": paragrafos,
                    "imaxe_nome": pax.get("pageimage")}
    return None


def imaxe_de(nome: str | None) -> dict | None:
    if not nome or re.search(r"\.svg$|mapa|escudo|flag|logo", nome, re.I):
        return None
    try:
        c = _pedir(COMMONS, {"action": "query", "titles": f"File:{nome}",
                             "prop": "imageinfo", "iiprop": "extmetadata",
                             "format": "json"})
    except Exception:
        return None
    info = next(iter(c.get("query", {}).get("pages", {}).values()), {})
    meta = (info.get("imageinfo") or [{}])[0].get("extmetadata") or {}
    lic = (meta.get("LicenseShortName") or {}).get("value") or ""
    if not _licenza_libre(lic):
        return None
    return {
        "url": "https://commons.wikimedia.org/wiki/Special:FilePath/"
               + urllib.parse.quote(nome.replace(" ", "_")) + "?width=600",
        "pagina": "https://commons.wikimedia.org/wiki/File:"
                  + urllib.parse.quote(nome.replace(" ", "_")),
        "licenza": lic,
    }


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    saida = []
    for sid, candidatos, clases in SERES:
        a = artigo_de(candidatos)
        time.sleep(0.4)
        if not a:
            print(f"  · {sid}: ningún artigo defendible")
            continue
        im = imaxe_de(a.get("imaxe_nome"))
        url = ("https://gl.wikipedia.org/wiki/"
               + urllib.parse.quote(a["titulo"].replace(" ", "_")))
        saida.append({
            "id": sid, "nome": a["titulo"], "clases": clases,
            "resumo": a["paragrafos"], "url": url,
            "imaxe": im,
        })
        print(f"  ✓ {sid}: «{a['titulo']}» · {len(a['paragrafos'])} parágrafos"
              + (f" · imaxe {im['licenza']}" if im else " · sen imaxe"))
    SAIDA.write_text(json.dumps({
        "actualizado": dt.date.today().isoformat(),
        "fonte": "Galipedia, a Wikipedia en galego",
        "licenza": "CC BY-SA 4.0",
        "atribucion": "Galipedia (CC BY-SA 4.0)",
        "nota": "Cada ser liga ao seu artigo. Galicia Encantada non se usa "
                "porque non declara licenza.",
        "seres": saida,
    }, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(f"\n  {len(saida)} seres servidos → {SAIDA.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
