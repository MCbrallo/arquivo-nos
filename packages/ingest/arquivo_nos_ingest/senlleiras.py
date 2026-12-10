"""
Árbores e formacións senlleiras de Galicia (Decreto 67/2007).

Isto non é un inventario forestal: é unha lista de individuos con nome. O
Decreto 67/2007 protexe árbores concretas —o carballo tal, na parroquia tal—
polo seu porte, idade ou valor cultural. Cada punto deste ficheiro é un ser
vivo identificado un por un pola asistencia técnica da USC (Antonio Rigueiro),
e por iso encaixa nun proxecto de memoria territorial: son os únicos seres
vivos que Galicia protexe pola súa biografía.

Dúas capas do mesmo servizo:
  0 — árbores individuais (157)
  1 — formacións: soutos, alamedas, carballeiras (48)

**Aviso sobre o diámetro.** O campo chámase `DIAM_COPA` e é o diámetro da
COPA, non o do tronco. Non hai diámetro normal nin perímetro de fuste nesta
capa, así que non se pode dicir "grosor do tronco" por moito que apeteza.

Licenza: o rexistro ISO desta capa é antigo e di "Consultar co responsable
dos datos", pero o aviso legal do portal de mapas da Xunta autoriza
expresamente a reutilización comercial e non comercial coa obriga de citar a
fonte. Cítase a Dirección Xeral de Patrimonio Natural.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path

import httpx

from .fontes import RexistroFontes, fonte_utilizable

FONTE_ID = "ideg-biodiversidade"
UA = ("ArquivoNos/0.1 (proxecto de memoria territorial de Galicia; "
      "contacto: https://arquivonos.com)")
BASE = ("https://ideg.xunta.gal/servizos/rest/services/DistribucionEspecies/"
        "Biodiversidade/MapServer/{capa}/query")

CAPAS = {
    0: "árbore",
    1: "formación",
}


def _consultar(c: httpx.Client, capa: int) -> dict:
    r = c.get(BASE.format(capa=capa), params={
        "where": "1=1", "outFields": "*", "outSR": "4326", "f": "geojson",
    })
    r.raise_for_status()
    doc = r.json()
    # O servizo avisa cando trunca. Se algún día pasa de 1.000, hai que paxinar.
    if doc.get("exceededTransferLimit"):
        raise RuntimeError(f"capa {capa}: resposta truncada, cómpre paxinar")
    return doc


def ingerir_senlleiras(raiz: Path, rexistro: RexistroFontes | None = None) -> dict:
    rexistro = rexistro or RexistroFontes.cargar()
    fonte_utilizable(rexistro[FONTE_ID])

    instante = dt.datetime.now(dt.timezone.utc)
    destino = raiz / "data" / "bronze" / FONTE_ID / instante.strftime("%Y-%m-%dT%H%M%SZ")
    destino.mkdir(parents=True, exist_ok=True)

    feicions = []
    contas: dict[str, int] = {}
    with httpx.Client(timeout=120.0, headers={"User-Agent": UA}) as c:
        for capa, clase in CAPAS.items():
            doc = _consultar(c, capa)
            bruto = json.dumps(doc, ensure_ascii=False).encode("utf-8")
            (destino / f"capa{capa}.geojson").write_bytes(bruto)
            contas[clase] = len(doc.get("features", []))

            for f in doc["features"]:
                p = f["properties"]
                nome = (p.get("NOME_VULG") or p.get("NOME_CIENT") or "").strip()
                if not nome or not f.get("geometry"):
                    continue
                altura = p.get("ALTURA") if capa == 0 else p.get("ALTURA_TOT")
                feicions.append({
                    "type": "Feature",
                    "properties": {
                        "n": nome,
                        "clase": clase,
                        "cientifico": (p.get("NOME_CIENT") or "").strip() or None,
                        "familia": (p.get("FAMILIA") or "").strip() or None,
                        "concello": (p.get("CONCELLO") or "").strip() or None,
                        "parroquia": (p.get("PARROQUIA") or "").strip() or None,
                        "lugar": (p.get("LUGAR") or "").strip() or None,
                        "altura_m": round(float(altura), 1) if altura else None,
                        # Diámetro da COPA, non do tronco. O nome do campo
                        # préstase a confusión e a etiqueta ten que dicilo.
                        "diam_copa_m": (
                            round(float(p["DIAM_COPA"]), 1)
                            if capa == 0 and p.get("DIAM_COPA") else None
                        ),
                        "codigo": (p.get("CODIGO") or "").strip() or None,
                    },
                    "geometry": {
                        "type": "Point",
                        "coordinates": [
                            round(f["geometry"]["coordinates"][0], 5),
                            round(f["geometry"]["coordinates"][1], 5),
                        ],
                    } if f["geometry"]["type"] == "Point" else f["geometry"],
                })

    feicions.sort(key=lambda f: (f["properties"]["concello"] or "", f["properties"]["n"]))

    web = raiz / "apps" / "web" / "public" / "datos"
    (web / "senlleiras.geojson").write_text(
        json.dumps({"type": "FeatureCollection", "features": feicions},
                   ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )
    (web / "senlleiras-meta.json").write_text(
        json.dumps({
            "actualizado": instante.date().isoformat(),
            "fonte": "Catálogo galego de árbores senlleiras (Decreto 67/2007) · "
                     "Dirección Xeral de Patrimonio Natural, Xunta de Galicia",
            "atribucion": "Fonte dos datos: Xunta de Galicia",
            "url_fonte": "https://xeocatalogo.xunta.gal/",
            "clase_evidencia": "dato_oficial",
            "nota": "Árbores e formacións protexidas unha a unha polo Decreto "
                    "67/2007, inventariadas pola USC. O diámetro que consta é o "
                    "da COPA, non o do tronco.",
            "contas": contas,
            "concellos": len({
                f["properties"]["concello"] for f in feicions
                if f["properties"]["concello"]
            }),
        }, ensure_ascii=False),
        encoding="utf-8",
    )

    manifesto = {
        "fonte": FONTE_ID,
        "ingerido_o": instante.isoformat(timespec="seconds"),
        "contas": contas,
        "no_mapa": len(feicions),
        "sha256": {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(destino.glob("*.geojson"))
        },
    }
    (destino / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return manifesto
