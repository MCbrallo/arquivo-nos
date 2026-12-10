"""
Microtoponimia de Galicia — Galicia Nomeada / RAG (§3.6, §10, lente LENDAS).

~478.000 microtopónimos xeorreferenciados con tipoloxía e transcrición
fonética. Ademais de toponimia pura, é a ponte cara á tradición oral:
"Fonte da Moura", "Pena dos Mouros", "Campo da Feira" codifican memoria.

O CSV trae o CONCELLO por NOME, non por código INE. Crúzase co Place
Registry por nome normalizado e a ingesta FALLA EN ALTO se queda sen
casar máis do 1 % das filas (ADR-0009): un desaxuste de nomes é un feito
que ten que ver unha persoa.
"""

from __future__ import annotations

import csv
import datetime as dt
import hashlib
import io
import json
import unicodedata
import zipfile
from collections import Counter
from pathlib import Path

import httpx

from .fontes import RexistroFontes, fonte_utilizable

FONTE_ID = "microtoponimia-galicia"
UA = "ArquivoNos/0.1 (proxecto de memoria territorial de Galicia; contacto: https://arquivonos.com)"


def _norm(nome: str) -> str:
    """Nome comparable: sen acentos, minúsculas, sen artigo inicial."""
    n = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode().lower().strip()
    for art in ("a ", "o ", "as ", "os "):
        if n.startswith(art):
            n = n[len(art):]
            break
    return n


# Variantes reais entre fontes oficiais, descubertas na primeira ingesta
# (2026-07-29): o IDEG usa formas longas e Galicia Nomeada as formas curtas
# do Nomenclátor. Non é un erro de ningunha das dúas: son variantes
# documentadas do mesmo lugar (§10). O alias apunta ao código INE.
# A táboa de alias vive en alias.py: estaba escrita aquí e en entidades.py
# coas mesmas entradas, e ía por unha terceira copia (ADR-0055).
from .alias import aplicar as _aplicar_alias


def _mapa_concellos(raiz: Path) -> dict[str, str]:
    """nome normalizado → código INE, desde o último bronze do Place Registry."""
    base = raiz / "data" / "bronze" / "ideg-limites-administrativos"
    lotes = sorted(p for p in base.glob("*") if p.is_dir() and not p.name.endswith("-puntos"))
    fc = json.loads((lotes[-1] / "concellos.geojson").read_text(encoding="utf-8"))
    mapa: dict[str, str] = {}
    for f in fc["features"]:
        p = f["properties"]
        ine = f"{int(p['CODCONC']):05d}"
        mapa[_norm(p["NAMEUNIT"])] = ine
    _aplicar_alias(mapa)
    return mapa


def _decodifica(datos: bytes) -> str:
    """O ficheiro non declara codificación; próbase UTF-8 e cáese a Latin-1."""
    try:
        return datos.decode("utf-8")
    except UnicodeDecodeError:
        return datos.decode("iso-8859-1")


def ingerir_toponimia(raiz: Path, rexistro: RexistroFontes | None = None) -> dict:
    rexistro = rexistro or RexistroFontes.cargar()
    fonte = rexistro[FONTE_ID]
    fonte_utilizable(fonte)

    assert fonte.endpoint
    instante = dt.datetime.now(dt.timezone.utc)
    destino = raiz / "data" / "bronze" / fonte.id / instante.strftime("%Y-%m-%dT%H%M%SZ")
    destino.mkdir(parents=True, exist_ok=True)

    with httpx.Client(timeout=600.0, follow_redirects=True, headers={"User-Agent": UA}) as c:
        r = c.get(fonte.endpoint)
        r.raise_for_status()
    (destino / "microtoponimia.zip").write_bytes(r.content)
    sha = hashlib.sha256(r.content).hexdigest()

    z = zipfile.ZipFile(io.BytesIO(r.content))
    nome_csv = z.namelist()[0]
    texto = _decodifica(z.read(nome_csv))

    mapa = _mapa_concellos(raiz)
    lector = csv.DictReader(io.StringIO(texto), delimiter=";")

    por_concello: dict[str, list[dict]] = {}
    sen_casar: Counter[str] = Counter()
    total = 0
    for fila in lector:
        total += 1
        try:
            lat = float((fila.get("LATITUDE") or "").replace(",", "."))
            lon = float((fila.get("LONXITUDE") or "").replace(",", "."))
        except ValueError:
            continue
        ine = mapa.get(_norm(fila.get("CONCELLO") or ""))
        if not ine:
            sen_casar[(fila.get("CONCELLO") or "??").strip()] += 1
            continue
        por_concello.setdefault(ine, []).append({
            "type": "Feature",
            "properties": {
                "n": (fila.get("TOPONIMO") or "").strip(),
                "t": (fila.get("TIPOLOXIA") or "").strip(),
                "st": (fila.get("SUBTIPOLOXIA") or "").strip(),
                "pa": (fila.get("PARROQUIA") or "").strip(),
                "f": (fila.get("FONETICA") or "").strip(),
            },
            "geometry": {"type": "Point", "coordinates": [round(lon, 5), round(lat, 5)]},
        })

    n_sen_casar = sum(sen_casar.values())
    if total and n_sen_casar / total > 0.01:
        raise RuntimeError(
            f"Microtoponimia: {n_sen_casar:,} de {total:,} filas sen casar co "
            f"Place Registry. Principais: {sen_casar.most_common(10)}"
        )

    # A toponimia, o DOG enteiro e o patrimonio en bruto son entrada da
    # cadea e non os pide ningunha páxina: viven fóra do que se serve
    # (ver scripts/rutas.py).
    web = raiz / "data" / "silver" / "toponimia"
    web.mkdir(parents=True, exist_ok=True)
    for old in web.glob("*.geojson"):
        old.unlink()
    for ine, feats in por_concello.items():
        (web / f"{ine}.geojson").write_text(
            json.dumps({"type": "FeatureCollection", "features": feats},
                       ensure_ascii=False),
            encoding="utf-8",
        )

    manifesto = {
        "fonte": fonte.id,
        "ficheiro": nome_csv,
        "sha256_zip": sha,
        "ingerido_o": instante.isoformat(timespec="seconds"),
        "filas": total,
        "toponimos_cargados": sum(len(v) for v in por_concello.values()),
        "sen_casar": n_sen_casar,
        "sen_casar_detalle": dict(sen_casar.most_common(20)),
        "concellos": len(por_concello),
        "licenza": {"id": fonte.licenza.id,
                    "atribucion": fonte.licenza.atribucion_obrigatoria},
    }
    (destino / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return manifesto
