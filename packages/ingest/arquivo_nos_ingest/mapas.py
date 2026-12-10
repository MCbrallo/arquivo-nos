"""
Mapoteca histórica — mapas antigos de Galicia desde Wikimedia Commons.

Recolle a árbore de categorías baixo «Old maps of Galicia (Spain)»: séculos
XVI-XX, a Carta Xeométrica de Fontán (1845) folla a folla, portulanos,
mappae mundi e os mapas do Reino de Galicia. Cada ficheiro trae a SÚA
licenza nos metadatos estruturados de Commons e amósase peza a peza; a
maioría son dominio público por antigüidade, pero non se presume: lese.

A API de Commons é pública e sen credencial; as miniaturas sérvense desde
upload.wikimedia.org, que permite ligazón directa.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import time
from pathlib import Path

import httpx

from .fontes import RexistroFontes, fonte_utilizable

FONTE_ID = "wikimedia-commons-mapas"
API = "https://commons.wikimedia.org/w/api.php"
UA = "ArquivoNos/0.1 (proxecto de memoria territorial de Galicia; contacto: https://arquivonos.com)"
RAIZ_CAT = "Category:Old maps of Galicia (Spain)"
PAUSA_S = 0.3
LARGO_MINIATURA = 480

# Século lexible desde o nome da categoría.
SECULOS = {
    "16th-century": "XVI", "17th-century": "XVII", "18th-century": "XVIII",
    "19th-century": "XIX", "20th-century": "XX",
}


def _limpar(texto: str | None) -> str:
    """Os metadatos de Commons veñen en HTML; quédanos o texto plano."""
    if not texto:
        return ""
    t = re.sub(r"<[^>]+>", " ", texto)
    return re.sub(r"\s+", " ", t).strip()


def _categoria(cliente: httpx.Client, cat: str) -> tuple[list[str], list[str]]:
    """Devolve (subcategorías, ficheiros) dunha categoría, paxinando."""
    subcats, ficheiros = [], []
    params = {
        "action": "query", "list": "categorymembers", "cmtitle": cat,
        "cmlimit": "500", "format": "json",
    }
    while True:
        r = cliente.get(API, params=params)
        r.raise_for_status()
        d = r.json()
        for m in d.get("query", {}).get("categorymembers", []):
            if m["ns"] == 14:
                subcats.append(m["title"])
            elif m["ns"] == 6:
                ficheiros.append(m["title"])
        cont = d.get("continue", {}).get("cmcontinue")
        if not cont:
            return subcats, ficheiros
        params["cmcontinue"] = cont
        time.sleep(PAUSA_S)


def _info_ficheiros(cliente: httpx.Client, titulos: list[str]) -> list[dict]:
    """Metadatos e miniatura de ata 50 ficheiros por petición."""
    out = []
    for i in range(0, len(titulos), 50):
        lote = titulos[i : i + 50]
        r = cliente.get(API, params={
            "action": "query", "titles": "|".join(lote),
            "prop": "imageinfo",
            "iiprop": "url|extmetadata|size",
            "iiurlwidth": str(LARGO_MINIATURA),
            "format": "json",
        })
        r.raise_for_status()
        for pax in r.json().get("query", {}).get("pages", {}).values():
            ii = (pax.get("imageinfo") or [None])[0]
            if not ii:
                continue
            em = ii.get("extmetadata", {})

            def meta(clave: str) -> str:
                return _limpar((em.get(clave) or {}).get("value"))

            out.append({
                "titulo": pax.get("title", "").removeprefix("File:"),
                "data": meta("DateTimeOriginal")[:60],
                "autor": meta("Artist")[:120],
                "licenza": meta("LicenseShortName") or "sen declarar",
                "miniatura": ii.get("thumburl"),
                "ficheiro": ii.get("url"),
                "paxina": ii.get("descriptionurl"),
                "ancho": ii.get("width"),
            })
        time.sleep(PAUSA_S)
    return out


def ingerir_mapoteca(raiz: Path, rexistro: RexistroFontes | None = None) -> dict:
    rexistro = rexistro or RexistroFontes.cargar()
    fonte = rexistro[FONTE_ID]
    fonte_utilizable(fonte)

    instante = dt.datetime.now(dt.timezone.utc)
    destino = raiz / "data" / "bronze" / fonte.id / instante.strftime("%Y-%m-%dT%H%M%SZ")
    destino.mkdir(parents=True, exist_ok=True)

    coleccions: dict[str, list[dict]] = {}
    vistos: set[str] = set()

    with httpx.Client(timeout=60.0, headers={"User-Agent": UA}) as c:
        subcats, soltos = _categoria(c, RAIZ_CAT)
        # a raíz + un nivel de subcategorías: cobre séculos, Fontán, Teixeira,
        # portulanos e provincias sen meterse en toda a árbore de Commons
        grupos: list[tuple[str, list[str]]] = [("(raíz)", soltos)]
        for sub in subcats:
            _ignoradas, fich = _categoria(c, sub)
            grupos.append((sub.removeprefix("Category:"), fich))
            time.sleep(PAUSA_S)

        for nome_grupo, titulos in grupos:
            novos = [t for t in titulos if t not in vistos]
            vistos.update(novos)
            if not novos:
                continue
            coleccions[nome_grupo] = _info_ficheiros(c, novos)

    (destino / "mapoteca-cru.json").write_text(
        json.dumps(coleccions, ensure_ascii=False), encoding="utf-8"
    )

    # --- Silver: lista plana ordenada por século/colección ------------------
    def orde(nome: str) -> tuple:
        for prefixo, seculo in SECULOS.items():
            if nome.startswith(prefixo):
                return (0, list(SECULOS).index(prefixo))
        if "portolan" in nome or "mappae" in nome:
            return (0, -1)          # o máis antigo primeiro
        if "Carta geométrica" in nome:
            return (1, 0)           # Fontán destacado tras os séculos
        return (2, 0)

    saida = []
    for nome_grupo in sorted(coleccions, key=orde):
        mapas = coleccions[nome_grupo]
        etiqueta = nome_grupo
        for prefixo, seculo in SECULOS.items():
            if nome_grupo.startswith(prefixo):
                etiqueta = f"Século {seculo}"
        if "Carta geométrica" in nome_grupo:
            etiqueta = "Carta Xeométrica de Galicia — Domingo Fontán (1845)"
        saida.append({
            "coleccion": etiqueta,
            "mapas": [m for m in mapas if m.get("miniatura")],
        })

    web = raiz / "apps" / "web" / "public" / "datos"
    (web / "mapoteca.json").write_text(
        json.dumps({
            "actualizado": instante.date().isoformat(),
            "fonte": "Wikimedia Commons — Old maps of Galicia (Spain)",
            "nota_licenzas": "Cada mapa amosa a súa licenza propia; a maioría "
                             "son dominio público por antigüidade.",
            "coleccions": saida,
        }, ensure_ascii=False),
        encoding="utf-8",
    )

    total = sum(len(g["mapas"]) for g in saida)
    manifesto = {
        "fonte": fonte.id,
        "ingerido_o": instante.isoformat(timespec="seconds"),
        "coleccions": len(saida),
        "mapas": total,
        "sha256": hashlib.sha256(
            (destino / "mapoteca-cru.json").read_bytes()
        ).hexdigest(),
    }
    (destino / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return manifesto


# =============================================================================
# Cruce por concello: que mapas antigos mencionan cada lugar
# =============================================================================

def cruzar_concellos(raiz: Path) -> dict:
    """
    Casa os títulos da mapoteca contra os nomes dos concellos (mesmo criterio
    ca memoria.py: maiúscula inicial e bordo de palabra; son MENCIÓNS no
    título, non xeorreferenciación). Escribe mapas-concello.json.
    """
    import unicodedata

    def sen_acentos(t: str) -> str:
        return "".join(
            c for c in unicodedata.normalize("NFKD", t)
            if not unicodedata.combining(c)
        )

    web = raiz / "apps" / "web" / "public" / "datos"
    doc = json.loads((web / "mapoteca.json").read_text(encoding="utf-8"))

    base = raiz / "data" / "bronze" / "ideg-limites-administrativos"
    lotes = sorted(p for p in base.glob("*") if p.is_dir() and not p.name.endswith("-puntos"))
    fc = json.loads((lotes[-1] / "concellos.geojson").read_text(encoding="utf-8"))
    # Os nomes HISTÓRICOS son a chave deste cruce, e faltaban. Un mapa de
    # 1845 non di «Pontedeume» nin «Fisterra»: di «Puentedeume» e
    # «Finisterre». Buscar só a forma actual nun corpus de cartografía antiga
    # é buscar o nome equivocado, e por iso só casaban 36 concellos.
    # As formas históricas veñen dos censos do INE (1842-2021), xa ingeridas.
    historicos: dict[str, list[str]] = {}
    censos = web / "censos.json"
    if censos.exists():
        doc_c = json.loads(censos.read_text(encoding="utf-8"))
        for ine, serie in (doc_c.get("series") or {}).items():
            nomes = serie.get("nomes_historicos") or []
            historicos[ine] = [n for n in nomes if isinstance(n, str) and len(n) > 3]

    # Agrúpanse POR CONCELLO. A primeira versión disto gardaba unha lista
    # plana e saía do bucle no primeiro acerto para non repetir formas do
    # mesmo concello; o que facía en realidade era impedir que un mapa se
    # asignase a máis dun concello, e o reconto baixou de 36 a 29. Un mapa
    # que nomea Fisterra e Muros pertence aos dous.
    # Unha forma histórica ambigua fai máis mal ca ben. «Castro» figura como
    # nome antigo de Miño, pero é tamén media Galicia: casaría con calquera
    # mapa que nomee un castro. O criterio non se adiviña, mídese: se a forma
    # aparece como palabra no nome doutro concello, descártase.
    todos_os_nomes = [
        sen_acentos(f["properties"]["NAMEUNIT"]).lower() for f in fc["features"]
    ]

    def ambigua(forma: str, ine_propio: str, nome_propio: str) -> bool:
        alvo = sen_acentos(forma).lower().strip()
        if alvo == sen_acentos(nome_propio).lower():
            return False
        pat = re.compile(r"(?<![\w])" + re.escape(alvo) + r"(?![\w])")
        return sum(1 for n in todos_os_nomes if pat.search(n)) > 1

    patrons: dict[str, list] = {}
    descartadas: list[str] = []
    for f in fc["features"]:
        nome = f["properties"]["NAMEUNIT"]
        ine = f"{int(f['properties']['CODCONC']):05d}"
        formas = [nome]
        for h in historicos.get(ine, []):
            if ambigua(h, ine, nome):
                descartadas.append(f"{h} ({nome})")
            else:
                formas.append(h)
        vistos = set()
        for posicion, forma in enumerate(formas):
            alvo = sen_acentos(re.sub(r"^(A|O|As|Os|La|El|Las|Los)\s+", "", forma)).strip()
            # Un nome curto casa con calquera cousa, PERO iso vale só para as
            # formas históricas. Aplicalo tamén ao nome actual botaba fóra a
            # Zas, Oza e Mos, que existen e teñen dereito a saír no mapa: o
            # reconto baixara de 36 a 33 sen que ninguén o pedise.
            if posicion > 0 and len(alvo) < 5:
                continue
            if not alvo or alvo.lower() in vistos:
                continue
            vistos.add(alvo.lower())
            patrons.setdefault(ine, []).append((
                forma,
                re.compile(r"(?<![\w])" + re.escape(alvo) + r"(?![\w])", re.I),
            ))

    por_concello: dict[str, list[dict]] = {}
    for col in doc["coleccions"]:
        for m in col["mapas"]:
            alvo = sen_acentos(m["titulo"])
            for ine, formas in patrons.items():
                # Só a primeira forma que casa deste concello: dous alias do
                # mesmo lugar non son dous mapas.
                acerto = next((f2 for f2, pat in formas if pat.search(alvo)), None)
                if not acerto:
                    continue
                pezas = por_concello.setdefault(ine, [])
                if len(pezas) < 8 and not any(x["t"] == m["titulo"] for x in pezas):
                    pezas.append({
                        "t": m["titulo"], "min": m["miniatura"],
                        "pax": m["paxina"], "d": m["data"],
                        "lic": m["licenza"],
                        # Con que nome apareceu: se foi por unha forma
                        # histórica, iso é información, non ruído.
                        "como": acerto,
                    })

    (web / "mapas-concello.json").write_text(
        json.dumps({
            "nota": "Mapas antigos co nome do concello no título, incluídas as formas históricas dos censos (Puentedeume, Finisterre…). Son MENCIÓNS no título, non xeorreferenciación, e poden incluír homónimos.",
            "por_concello": dict(sorted(por_concello.items())),
        }, ensure_ascii=False),
        encoding="utf-8",
    )
    por_forma_historica = sum(
        1 for v in por_concello.values() for x in v
        if x.get("como") and x["como"] not in {
            f["properties"]["NAMEUNIT"] for f in fc["features"]
        }
    )
    return {"concellos": len(por_concello),
            "asignacions": sum(len(v) for v in por_concello.values()),
            "por_forma_historica": por_forma_historica,
            "formas_descartadas": sorted(set(descartadas))}
