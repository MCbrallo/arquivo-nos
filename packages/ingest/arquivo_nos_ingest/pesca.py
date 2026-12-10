"""
Pesca de Galicia — primeira venda nas lonxas (2003-2025).

O dataset máis "Arquivo Nós" que existe: mar, economía, territorio e tempo
nun só ficheiro por ano. Descarga directa en CSV sen credencial.

Formato (sen cabeceira, ; como separador, iso-8859-1 con BOM):
  data ; grupo ; código FAO ; especie ; provincia ; zona ; lonxa ;
  kg ; importe € ; €/kg

Un ano son ~18 MB e ~200.000 liñas: NON se manda iso ao navegador. O
conector agrega por lonxa e por especie, que é o que conta unha historia:
que se descarga en cada porto e como cambiou en vinte anos.
"""

from __future__ import annotations

import csv
import datetime as dt
import hashlib
import io
import json
import time
from collections import defaultdict
from pathlib import Path

import httpx

from .fontes import RexistroFontes, fonte_utilizable

FONTE_ID = "pescadegalicia"
UA = "ArquivoNos/0.1 (proxecto de memoria territorial de Galicia; contacto: https://arquivonos.com)"
BASE = "https://www.pescadegalicia.gal/descargas/pescafresca/pescafresca{ano}.csv"
PRIMEIRO_ANO = 2003


def _num(t: str) -> float:
    try:
        return float(t.replace(".", "").replace(",", "."))
    except (ValueError, AttributeError):
        return 0.0


def ingerir_pesca(
    raiz: Path,
    ano_ata: int | None = None,
    rexistro: RexistroFontes | None = None,
) -> dict:
    rexistro = rexistro or RexistroFontes.cargar()
    fonte = rexistro[FONTE_ID]
    fonte_utilizable(fonte)

    ano_ata = ano_ata or dt.date.today().year - 1
    instante = dt.datetime.now(dt.timezone.utc)
    destino = raiz / "data" / "bronze" / FONTE_ID / instante.strftime("%Y-%m-%dT%H%M%SZ")
    destino.mkdir(parents=True, exist_ok=True)

    # agregados: por (lonxa, ano) e por (especie, ano)
    lonxas: dict[tuple[str, int], dict] = defaultdict(lambda: {"kg": 0.0, "eur": 0.0})
    especies: dict[tuple[str, int], dict] = defaultdict(lambda: {"kg": 0.0, "eur": 0.0})
    meta_lonxa: dict[str, dict] = {}
    anos: list[int] = []

    with httpx.Client(timeout=300.0, follow_redirects=True,
                      headers={"User-Agent": UA}) as c:
        for ano in range(PRIMEIRO_ANO, ano_ata + 1):
            try:
                r = c.get(BASE.format(ano=ano))
                r.raise_for_status()
            except httpx.HTTPError:
                continue
            (destino / f"{ano}.csv").write_bytes(r.content)
            # BOM de UTF-8 e corpo UTF-8 (confirmado con decode estrito).
            # O BOM quítase en BYTES: se se quita despois de decodificar
            # queda un carácter fantasma que rompe o primeiro campo.
            datos = r.content
            if datos[:3] == b"\xef\xbb\xbf":
                datos = datos[3:]
            texto = datos.decode("utf-8")
            lector = csv.reader(io.StringIO(texto), delimiter=";")
            filas = 0
            for f in lector:
                if len(f) < 10:
                    continue
                _data, grupo, _fao, especie, prov, zona, lonxa, kg, eur, _pr = f[:10]
                lonxa = lonxa.strip().rstrip(".")
                especie = especie.strip()
                if not lonxa or not especie:
                    continue
                k, e = _num(kg), _num(eur)
                lonxas[(lonxa, ano)]["kg"] += k
                lonxas[(lonxa, ano)]["eur"] += e
                especies[(especie, ano)]["kg"] += k
                especies[(especie, ano)]["eur"] += e
                meta_lonxa.setdefault(lonxa, {"prov": prov.strip(), "zona": zona.strip()})
                filas += 1
            anos.append(ano)
            print(f"    {ano}: {filas:,} vendas", flush=True)
            time.sleep(0.5)

    por_lonxa: dict[str, dict] = {}
    for (lonxa, ano), v in lonxas.items():
        d = por_lonxa.setdefault(lonxa, {**meta_lonxa.get(lonxa, {}), "serie": {}})
        d["serie"][ano] = {"kg": round(v["kg"]), "eur": round(v["eur"])}

    top_especies = sorted(
        ({"n": esp, "kg": round(sum(v["kg"] for (e2, _a), v in especies.items() if e2 == esp)),
          "eur": round(sum(v["eur"] for (e2, _a), v in especies.items() if e2 == esp))}
         for esp in {e for e, _a in especies}),
        key=lambda x: -x["eur"],
    )[:40]

    web = raiz / "apps" / "web" / "public" / "datos"
    (web / "pesca.json").write_text(
        json.dumps({
            "actualizado": instante.date().isoformat(),
            "fonte": "Pesca de Galicia · Consellería do Mar (primeira venda en lonxa)",
            "atribucion": "Fonte dos datos: Xunta de Galicia",
            "anos": sorted(anos),
            "nota": "Primeira venda rexistrada en lonxa. Non é a captura total: "
                    "o que non pasa por lonxa non aparece.",
            "lonxas": dict(sorted(por_lonxa.items())),
            "top_especies": top_especies,
        }, ensure_ascii=False),
        encoding="utf-8",
    )

    manifesto = {
        "fonte": FONTE_ID,
        "ingerido_o": instante.isoformat(timespec="seconds"),
        "anos": sorted(anos),
        "lonxas": len(por_lonxa),
        "especies": len({e for e, _a in especies}),
        "sha256_ultimo": hashlib.sha256(
            (destino / f"{anos[-1]}.csv").read_bytes()
        ).hexdigest() if anos else None,
    }
    (destino / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return manifesto
