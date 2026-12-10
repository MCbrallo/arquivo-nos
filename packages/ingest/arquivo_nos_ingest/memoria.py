"""
MEMORIA — promoción do fondo dixital cosechado (Hispana) a silver por concello.

Le TODOS os lotes de bronze de hispana-oai (Galiciana, prensa histórica...),
parsea os rexistros Dublin Core e xeolocalízaos por topónimo contra o Place
Registry. O resultado é un ficheiro por concello coas pezas do fondo que o
mencionan: fotografías antigas, mapas, libros, cabeceiras de prensa.

HONESTIDADE (§3.2, mesmo criterio ca a Gazeta): a asociación é POR MENCIÓN
do nome do concello nos metadatos, non unha xeolocalización verificada.
"Muros" pode ser o concello ou unha parede; a interface etiquétao como
mencións e liga sempre á peza orixinal para que cada quen xulgue.

Deseñado para medrar: cada nova colleita en bronze entra na seguinte
promoción sen cambiar nada.
"""

from __future__ import annotations

import datetime as dt
import json
import re
import unicodedata
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

NS = {
    "oai": "http://www.openarchives.org/OAI/2.0/",
    "dc": "http://purl.org/dc/elements/1.1/",
    "oai_dc": "http://www.openarchives.org/OAI/2.0/oai_dc/",
}

N_POR_CONCELLO = 40   # límite por concello no silver: abonda para a ficha


def _norm(t: str) -> str:
    return unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode().lower()


def _cargar_concellos(raiz: Path) -> list[tuple[str, str, re.Pattern]]:
    """(ine, nome, patrón) por concello. O patrón esixe MAIÚSCULA inicial e
    bordo de palabra: reduce (non elimina) o ruído de nomes comúns como
    Muros ou Padrón."""
    base = raiz / "data" / "bronze" / "ideg-limites-administrativos"
    lotes = sorted(p for p in base.glob("*") if p.is_dir() and not p.name.endswith("-puntos"))
    fc = json.loads((lotes[-1] / "concellos.geojson").read_text(encoding="utf-8"))
    out = []
    for f in fc["features"]:
        nome = f["properties"]["NAMEUNIT"]
        ine = f"{int(f['properties']['CODCONC']):05d}"
        sen_artigo = re.sub(r"^(A|O|As|Os)\s+", "", nome)
        # busca sobre texto normalizado sen acentos, pero conservando maiúsculas
        alvo = _norm_conservando_maiusculas(sen_artigo)
        pat = re.compile(r"(?<![\w])" + re.escape(alvo) + r"(?![\w])")
        out.append((ine, nome, pat))
    return out


def _norm_conservando_maiusculas(t: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFKD", t) if not unicodedata.combining(c)
    )


def _parsear_rexistro(rec: ET.Element) -> dict | None:
    header = rec.find("oai:header", NS)
    md = rec.find(".//oai_dc:dc", NS)
    if header is None or md is None:
        return None
    if header.get("status") == "deleted":
        return None

    def campos(nome: str) -> list[str]:
        return [
            (e.text or "").strip()
            for e in md.findall(f"dc:{nome}", NS)
            if e.text and e.text.strip()
        ]

    titulo = (campos("title") or [""])[0]
    if not titulo:
        return None
    ids = campos("identifier")
    url = next((i for i in ids if i.startswith("http")), None)
    datas = campos("date")
    return {
        "t": titulo[:220],
        "d": (datas or [None])[0],
        "tipo": (campos("type") or [None])[0],
        "url": url,
        "texto_busca": " ".join([titulo] + campos("subject") + campos("coverage"))[:600],
    }


def _acumular(caixa: dict, r: dict, set_spec: str) -> None:
    """
    Acumula unha peza no concello DURANTE o escaneo, agrupando a prensa por
    cabeceira. O fondo está dominado por publicacións por NÚMERO (cada número
    do Boletín Oficial é un rexistro): soltos non contan nada; agrupados
    quedan como "BOP de Lugo — 1.486 números, 1844-1908", que si é memoria
    lexible. Fotos, mapas e libros quedan como pezas soltas.
    """
    titulo = r["t"]
    e_serie = ":" in titulo and (
        "Número" in titulo or "Numero" in titulo or "núm" in titulo.lower()
    )
    if e_serie:
        cabeceira = titulo.split(":")[0].strip()
        g = caixa["grupos"].setdefault(
            cabeceira,
            {"t": cabeceira, "n": 0, "desde": None, "ata": None,
             "url": r.get("url"), "f": set_spec},
        )
        g["n"] += 1
        m = re.search(r"\b(1[6-9]\d\d|20\d\d)\b", str(r.get("d") or ""))
        if m:
            ano = int(m.group(1))
            g["desde"] = ano if g["desde"] is None else min(g["desde"], ano)
            g["ata"] = ano if g["ata"] is None else max(g["ata"], ano)
    elif len(caixa["soltas"]) < 12:
        caixa["soltas"].append({**r, "f": set_spec})


def _pechar(caixa: dict, total_mencions: int) -> dict:
    publicacions = sorted(caixa["grupos"].values(), key=lambda x: -x["n"])[:10]
    return {
        "mencions": total_mencions,
        "publicacions": publicacions,
        "pezas": caixa["soltas"],
    }


def promover_memoria(raiz: Path) -> dict:
    base = raiz / "data" / "bronze" / "hispana-oai"
    lotes = sorted(p for p in base.glob("*") if p.is_dir())
    if not lotes:
        raise FileNotFoundError("Non hai colleitas de Hispana en bronze.")

    concellos = _cargar_concellos(raiz)
    por_concello: dict[str, dict] = {}
    contas: Counter[str] = Counter()
    total = 0
    sen_casar = 0
    paxinas = 0

    for lote in lotes:
        set_spec = lote.name.split("-")[-1]
        for ficheiro in sorted(lote.glob("paxina-*.xml")):
            paxinas += 1
            try:
                arbore = ET.parse(ficheiro)
            except ET.ParseError:
                continue
            for rec in arbore.getroot().iter(f"{{{NS['oai']}}}record"):
                r = _parsear_rexistro(rec)
                if not r:
                    continue
                total += 1
                alvo = _norm_conservando_maiusculas(r.pop("texto_busca"))
                casado = False
                for ine, _nome, pat in concellos:
                    if pat.search(alvo):
                        casado = True
                        contas[ine] += 1
                        _acumular(por_concello.setdefault(
                            ine, {"grupos": {}, "soltas": []}
                        ), r, set_spec)
                if not casado:
                    sen_casar += 1

    web = raiz / "apps" / "web" / "public" / "datos" / "memoria"
    web.mkdir(parents=True, exist_ok=True)
    for old in web.glob("*.json"):
        old.unlink()
    for ine, caixa in por_concello.items():
        (web / f"{ine}.json").write_text(
            json.dumps(_pechar(caixa, contas[ine]), ensure_ascii=False),
            encoding="utf-8",
        )

    resumo = {
        "actualizado": dt.date.today().isoformat(),
        "fonte": "Fondo dixital de Galiciana e da Biblioteca Virtual de Prensa "
                 "Histórica, cosechado a través de Hispana (Ministerio de Cultura)",
        "licenza_metadatos": "CC0 1.0",
        "aviso": "Asociación por mención do nome do concello nos metadatos; "
                 "pode incluír homónimos. Cada peza liga ao orixinal.",
        "rexistros_procesados": total,
        "con_concello": total - sen_casar,
        "por_concello": {k: contas[k] for k in sorted(contas)},
    }
    (raiz / "apps" / "web" / "public" / "datos" / "memoria-resumo.json").write_text(
        json.dumps(resumo, ensure_ascii=False), encoding="utf-8"
    )
    return {
        "paxinas": paxinas,
        "rexistros": total,
        "con_concello": total - sen_casar,
        "concellos": len(por_concello),
    }
