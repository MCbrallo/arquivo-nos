"""
Gazeta de Madrid (1661-1959) — tres séculos de sucesos oficiais por topónimo.

O buscador histórico do BOE admite busca por TÍTULO, que para topónimos é
moito máis precisa ca o texto completo. A receita (descuberta probando o
2026-07-29; o formulario é GET e acepta UTF-8):

    gazeta.php?campo[1]=TITULOS&dato[1]={termo}&operador[1]=and
              &accion=Buscar&page_hits=50
              &sort_field[0]=FPU&sort_order[0]=asc      ← as MÁIS ANTIGAS

HONESTIDADE CON HOMÓNIMOS (§3.2): buscar "Padrón" no título trae tamén
padróns municipais de toda España, e "Muros" trae muros de contención.
O que se garda etiquétase como «disposicións co termo no título», nunca
como «sucesos deste concello». A ficha dío e liga á busca viva para que
cada quen xulgue.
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

FONTE_ID = "boe-gazeta"
UA = "ArquivoNos/0.1 (proxecto de memoria territorial de Galicia; contacto: https://arquivonos.com)"
PAUSA_S = 0.5
N_EXEMPLOS = 5


def url_busca(termo: str, hits: int = 50) -> str:
    from urllib.parse import quote
    t = quote(termo, safe="")
    return (
        "https://www.boe.es/buscar/gazeta.php"
        f"?campo%5B1%5D=TITULOS&dato%5B1%5D={t}&operador%5B1%5D=and"
        f"&accion=Buscar&page_hits={hits}"
        "&sort_field%5B0%5D=FPU&sort_order%5B0%5D=asc"
    )


def parsear(html: str) -> tuple[int, list[dict]]:
    """Devolve (total_declarado, resultados da páxina)."""
    m = re.search(r"Resultados 1 a \d+ de ([\d.]+)", html)
    if m:
        total = int(m.group(1).replace(".", ""))
    elif re.search(
        r"No se han encontrado documentos|no (?:ha )?produ[jc]o resultados|sin resultados",
        html, re.I,
    ):
        # Mensaxe literal comprobada o 2026-07-29 (p.ex. Cabana de Bergantiños:
        # cero disposicións co nome no título).
        total = 0
    else:
        total = -1  # estrutura descoñecida: que o chamador proteste

    bloques = re.findall(
        r'<li class="resultado-busqueda">(.*?)</li>\s*(?=<li class="resultado-busqueda">|</ul>)',
        html, re.S,
    )
    out = []
    for b in bloques:
        t = re.search(r'<p class="linea-pub">(.*?)</p>', b, re.S)
        d = re.search(r"de (\d{2}/\d{2}/\d{4})", b)
        pdf = re.search(r'href="(/datos/pdfs/[^"]+)"', b)
        ref = re.search(r"Referencia (BOE-[A-Z]-\d{4}-\d+)", b)
        titulo = re.sub(r"<[^>]+>", "", t.group(1)) if t else ""
        titulo = re.sub(r"\s+", " ", titulo).strip()
        out.append({
            "t": titulo[:280],
            "d": d.group(1) if d else None,
            "ref": ref.group(1) if ref else None,
            "pdf": ("https://www.boe.es" + pdf.group(1)) if pdf else None,
        })
    return total, out


def _concellos(raiz: Path) -> list[tuple[str, str]]:
    base = raiz / "data" / "bronze" / "ideg-limites-administrativos"
    lotes = sorted(p for p in base.glob("*") if p.is_dir() and not p.name.endswith("-puntos"))
    fc = json.loads((lotes[-1] / "concellos.geojson").read_text(encoding="utf-8"))
    return sorted(
        (f"{int(f['properties']['CODCONC']):05d}", f["properties"]["NAMEUNIT"])
        for f in fc["features"]
    )


def ingerir_gazeta(raiz: Path, rexistro: RexistroFontes | None = None) -> dict:
    rexistro = rexistro or RexistroFontes.cargar()
    fonte = rexistro[FONTE_ID]
    fonte_utilizable(fonte)

    instante = dt.datetime.now(dt.timezone.utc)
    destino = raiz / "data" / "bronze" / fonte.id / instante.strftime("%Y-%m-%dT%H%M%SZ")
    destino.mkdir(parents=True, exist_ok=True)

    resultados: dict[str, dict] = {}
    raros: list[str] = []

    with httpx.Client(timeout=90.0, headers={"User-Agent": UA}) as c:
        for i, (ine, nome) in enumerate(_concellos(raiz)):
            # O termo de busca é o nome SEN o artigo: a Gazeta é castelá e
            # "A Coruña" non aparece así antes de 1983; "Coruña" atrapa as
            # dúas formas históricas ("La Coruña", "Coruña").
            termo = re.sub(r"^(A|O|As|Os)\s+", "", nome)
            url = url_busca(termo)
            try:
                r = c.get(url)
                r.raise_for_status()
            except httpx.HTTPError:
                raros.append(ine)
                continue
            html = r.content.decode("utf-8", errors="replace")
            (destino / f"{ine}.html").write_bytes(r.content)
            total, res = parsear(html)
            if total < 0:
                raros.append(ine)
                continue
            resultados[ine] = {
                "termo": termo,
                "n": total,
                "consulta": url,
                # os N máis antigos: a Gazeta ordenada asc é unha viaxe no tempo
                "mais_antigas": [x for x in res if x["d"]][:N_EXEMPLOS],
            }
            if i % 50 == 0:
                print(f"    {i}/313…", flush=True)
            time.sleep(PAUSA_S)

    if len(raros) > 10:
        raise RuntimeError(f"Gazeta: {len(raros)} consultas irrecoñecibles: {raros[:10]}")

    web = raiz / "apps" / "web" / "public" / "datos"
    web.mkdir(parents=True, exist_ok=True)
    (web / "gazeta.json").write_text(
        json.dumps({
            "actualizado": instante.date().isoformat(),
            "fonte": "Gazeta de Madrid (colección histórica do BOE, 1661-1959)",
            "atribucion": "Fuente de los datos: Agencia Estatal Boletín Oficial del Estado",
            "url_fonte": "https://www.boe.es/buscar/gazeta.php",
            "aviso_homonimos": (
                "Reconto de disposicións co termo no TÍTULO. Pode incluír "
                "homónimos doutras provincias ou usos comúns da palabra."
            ),
            "por_concello": dict(sorted(resultados.items())),
        }, ensure_ascii=False),
        encoding="utf-8",
    )

    manifesto = {
        "fonte": fonte.id,
        "ingerido_o": instante.isoformat(timespec="seconds"),
        "concellos_consultados": len(resultados),
        "fallos": raros,
        "total_disposicions": sum(v["n"] for v in resultados.values()),
        "sha256_exemplo": hashlib.sha256(
            (destino / f"{sorted(resultados)[0]}.html").read_bytes()
        ).hexdigest() if resultados else None,
    }
    (destino / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return manifesto
