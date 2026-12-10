"""
O monte que é de todos, e as leiras que deixaron de ser mil.

Dúas capas do Plan Básico Autonómico que estaban aí desde sempre e que
ninguén mirara, e que son os dous ocos máis grandes que a auditoría de
contido lle atopaba ao atlas despois da emigración.

## Os montes veciñais en man común

**3.290 montes**, preto dun cuarto do territorio galego. Non son públicos
nin privados: son dunha comunidade de veciños, indivisibles, inalienables e
imprescritibles. É unha figura xurídica **única en Europa** e é a maneira en
que se posúe unha cuarta parte deste país.

E a capa trae o que faltaba: o nome do monte, a comunidade titular, a
**data de clasificación** e a superficie. O plan de fontes daba por feito
que as datas esixían unha consulta administrativa ao Xurado Provincial.
Estaban publicadas.

## As concentracións parcelarias

**841 zonas con acordo firme.** É a maior transformación da paisaxe galega
do século XX e é invisible: xuntáronse parcelas, abríronse pistas,
arrincáronse valos, e **borráronse milleiros de microtopónimos**, que é
precisamente o que este proxecto colleitou con máis mimo.

Cada zona trae o seu decreto, a data do acordo firme, a superficie, cantas
parcelas había e cantas fincas quedaron. Ese par de números é a historia
enteira nunha liña.

## O que non se inventa

A capa de concentración di `PARCS` e `FINCAS`, e non documenta cal é cal.
Non se lles pon nome ata comprobalo contra unha zona coñecida: publícanse os
dous como veñen e a interface non afirma que un sexa «antes» e outro
«despois». Se despois se comproba, dise.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path

import httpx

from .alias import ine_vixente
from .fontes import RexistroFontes, fonte_utilizable

FONTE_ID = "ideg-patrimonio-cultural"   # o mesmo servizo PBA, xa verificado
BASE = "https://ideg.xunta.gal/servizos/rest/services/PBA"
UA = ("ArquivoNos/0.1 (proxecto de memoria territorial de Galicia; "
      "contacto: https://arquivonos.com)")

CAPAS = {
    "montes": {
        "ruta": "Afeccions_MontesVecinais", "capa": 7,
        "campos": ("IDMONTE,NOMEMONTE,CODIGOINEC,CONCELLO,LUGAR,TIPO,XESTION,"
                   "EXPEDIENTE,CLASIFICAD,DATACLASIF,SUPERFICIE,NOMEPERTEN"),
        "etiqueta": "Montes veciñais en man común",
        "paso": 500,
    },
    "concentracion": {
        "ruta": "Afeccions_ConcentracionsParcelarias", "capa": 1,
        "campos": ("ID,ZONA,CONCELLO,PROV,CODCONC,DECRETO,TITULOS,NSUPF,PROPS,"
                   "PARCS,FINCAS,FIRM_ACO,FASE_ULT"),
        "etiqueta": "Concentracións parcelarias con acordo firme",
        # Os polígonos das zonas son enormes: dous ocupan 78 kB. Pedindo os
        # mil que admite a capa, o servizo devolve un 500 sen máis
        # explicación. Cincuenta caben.
        "paso": 50,
    },
}


def _de_esri(f: dict) -> dict:
    """Un polígono en ArcGIS JSON, pasado a GeoJSON.

    Fai falla porque unha das dúas capas non serve `f=geojson`: devolve unha
    páxina de erro en HTML con código 200, que é a peor combinación posible.
    En `f=json` funciona ben, e a conversión é directa: os `rings` de ArcGIS
    xa veñen co exterior en sentido horario e os buracos ao revés, que é o
    que GeoJSON espera, así que só hai que envolvelos.
    """
    xeo = f.get("geometry") or {}
    aneis = xeo.get("rings")
    saida = None
    if aneis:
        saida = ({"type": "Polygon", "coordinates": aneis} if len(aneis) == 1
                 else {"type": "MultiPolygon", "coordinates": [[a] for a in aneis]})
    return {"type": "Feature", "properties": f.get("attributes") or {},
            "geometry": saida}


def _consultar(c: httpx.Client, ruta: str, capa: int, campos: str,
               paso: int = 1000) -> tuple[list[dict], list[dict]]:
    """Todo o contido dunha capa, paxinando polo que devolve o servizo."""
    saida: list[dict] = []
    peticions: list[dict] = []
    desde = 0
    formato = "geojson"
    while True:
        r = c.get(f"{BASE}/{ruta}/MapServer/{capa}/query", params={
            "where": "1=1", "outFields": campos, "f": formato,
            "outSR": 4326, "resultOffset": desde, "resultRecordCount": paso,
            "returnGeometry": "true",
        })
        r.raise_for_status()
        # Un 200 que devolve HTML é un erro disfrazado. Reintentase en ArcGIS
        # JSON, que esta capa si serve.
        if formato == "geojson" and not r.content.lstrip().startswith(b"{"):
            formato = "json"
            continue
        peticions.append({
            "url": str(r.url), "http": r.status_code, "bytes": len(r.content),
            "sha256": hashlib.sha256(r.content).hexdigest(),
        })
        d = r.json()
        if d.get("error"):
            raise RuntimeError(
                f"{ruta}/{capa} devolveu {d['error'].get('code')}: "
                f"{d['error'].get('message')}. Proba cun `paso` menor: as "
                f"capas de polígono grande non aguantan mil por petición.")
        lote = d.get("features", [])
        if not lote:
            break
        if formato == "json":
            lote = [_de_esri(x) for x in lote]
        saida.extend(lote)
        if len(lote) < paso:
            break
        # Polo devolto e non polo pedido (ADR-0103).
        desde += len(lote)
        if desde > 100_000:
            raise RuntimeError(f"Paxinación desbocada en {ruta}/{capa}")
    return saida, peticions


def _data(v) -> str | None:
    """As datas veñen en milisegundos desde 1970, ou non veñen."""
    if v in (None, "", 0):
        return None
    try:
        # `fromtimestamp` non acepta negativos en Windows, e aquí a maioría
        # das datas son anteriores a 1970: as concentracións empezaron nos
        # cincuenta. Cóntase desde a epoch a man.
        return (dt.datetime(1970, 1, 1, tzinfo=dt.timezone.utc)
                + dt.timedelta(milliseconds=int(v))).date().isoformat()
    except (ValueError, OSError, OverflowError):
        return None


def _txt(v) -> str | None:
    """Un campo de texto que ás veces vén como número.

    `DECRETO` vén como enteiro (20131200000) e `CONCELLO` como cadea, na
    mesma capa. Chamarlle `.strip()` a un enteiro rompe a colleita enteira
    despois de descargar oitocentas zonas.
    """
    if v in (None, ""):
        return None
    return str(v).strip() or None


def _num(v) -> float | None:
    try:
        return round(float(v), 2)
    except (TypeError, ValueError):
        return None


def ingerir_comunal(raiz: Path, rexistro: RexistroFontes | None = None) -> dict:
    rexistro = rexistro or RexistroFontes.cargar()
    fonte = rexistro[FONTE_ID]
    fonte_utilizable(fonte)

    instante = dt.datetime.now(dt.timezone.utc)
    destino = raiz / "data" / "bronze" / "ideg-comunal" / instante.strftime("%Y-%m-%dT%H%M%SZ")
    destino.mkdir(parents=True, exist_ok=True)
    silver = raiz / "data" / "silver"
    silver.mkdir(parents=True, exist_ok=True)
    web = raiz / "apps" / "web" / "public" / "datos"

    manifesto: dict = {
        "fonte": FONTE_ID,
        "servizo": "PBA",
        "ingerido_o": instante.isoformat(timespec="seconds"),
        "capas": {},
        "licenza": {"id": fonte.licenza.id,
                    "atribucion": fonte.licenza.atribucion_obrigatoria},
    }

    with httpx.Client(timeout=180.0, headers={"User-Agent": UA}) as c:
        for chave, cfg in CAPAS.items():
            feats, peticions = _consultar(c, cfg["ruta"], cfg["capa"],
                                          cfg["campos"], cfg.get("paso", 500))
            (destino / f"{chave}.geojson").write_text(
                json.dumps({"type": "FeatureCollection", "features": feats},
                           ensure_ascii=False), encoding="utf-8")

            # ── silver: o groso, fóra do que se serve ────────────────────
            limpo = []
            por_concello: dict[str, dict] = {}
            for f in feats:
                p = f.get("properties") or {}
                if chave == "montes":
                    # Os códigos do PBA son anteriores ás fusións de 2013 e
                    # 2016. Sen traducilos, catro concellos que xa non existen
                    # levarían monte e os dous que os herdaron non levarían
                    # ningún. Colleuno a porta de asignacións.
                    ine = ine_vixente(str(p.get("CODIGOINEC") or "").strip()[:5])
                    pr = {
                        # O identificador da fonte. Non se amosa, pero sen el
                        # non se pode volver preguntar por este monte
                        # concreto: hai 186 nomes repetidos e tres montes
                        # chámanse MEDA. Un dato que non se pode contrastar
                        # co seu orixe é un dato que hai que crer.
                        "id": _txt(p.get("IDMONTE")),
                        "n": _txt(p.get("NOMEMONTE")) or "(sen nome)",
                        "ine": ine,
                        "pa": _txt(p.get("LUGAR")),
                        "comunidade": _txt(p.get("NOMEPERTEN")),
                        "ha": _num(p.get("SUPERFICIE")),
                        "clasificado": _data(p.get("DATACLASIF")),
                        "expediente": _txt(p.get("EXPEDIENTE")),
                        "xestion": _txt(p.get("XESTION")),
                    }
                    if ine:
                        v = por_concello.setdefault(ine, {"n": 0, "ha": 0.0, "montes": []})
                        v["n"] += 1
                        v["ha"] = round(v["ha"] + (pr["ha"] or 0), 1)
                        v["montes"].append({k: pr[k] for k in
                                            ("id", "n", "comunidade", "ha",
                                             "clasificado")})
                else:
                    ine = ine_vixente(
                        str(int(float(p.get("CODCONC") or 0))).zfill(5))
                    pr = {
                        "id": _txt(p.get("ID")),
                        "n": _txt(p.get("ZONA")) or "(sen nome)",
                        "ine": ine,
                        # `DECRETO` non é un número de decreto: é a súa data,
                        # en milisegundos desde 1970 e negativa para todo o
                        # anterior, que é a maioría.
                        "decreto": _data(p.get("DECRETO")),
                        "acordo_firme": _data(p.get("FIRM_ACO")),
                        "fase": _txt(p.get("FASE_ULT")),
                        "ha": _num(p.get("NSUPF")),
                        "propietarios": p.get("PROPS"),
                        # `PARCS` e `FINCAS` non veñen documentados: publícanse
                        # como veñen e non se lles chama «antes» e «despois».
                        "parcs": p.get("PARCS"),
                        "fincas": p.get("FINCAS"),
                    }
                    if ine and ine != "00000":
                        v = por_concello.setdefault(ine, {"n": 0, "ha": 0.0, "zonas": []})
                        v["n"] += 1
                        v["ha"] = round(v["ha"] + (pr["ha"] or 0), 1)
                        v["zonas"].append({k: pr[k] for k in
                                           ("id", "n", "decreto",
                                            "acordo_firme", "ha", "parcs",
                                            "fincas")})
                limpo.append({"type": "Feature", "properties": pr,
                              "geometry": f.get("geometry")})

            (silver / f"{chave}.geojson").write_text(
                json.dumps({"type": "FeatureCollection", "features": limpo},
                           ensure_ascii=False, separators=(",", ":")),
                encoding="utf-8")
            (web / f"{chave}-resumo.json").write_text(
                json.dumps({
                    "actualizado": instante.date().isoformat(),
                    "fonte": f"{cfg['etiqueta']} (Plan Básico Autonómico, Xunta)",
                    "licenza": fonte.licenza.id,
                    "atribucion": fonte.licenza.atribucion_obrigatoria,
                    "total": {"n": len(limpo),
                              "ha": round(sum((x["properties"].get("ha") or 0)
                                              for x in limpo), 1)},
                    "por_concello": dict(sorted(por_concello.items())),
                }, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

            manifesto["capas"][chave] = {
                "etiqueta": cfg["etiqueta"],
                "elementos": len(limpo),
                "concellos": len(por_concello),
                "peticions": len(peticions),
                "sha256_primeira": peticions[0]["sha256"] if peticions else None,
            }
            print(f"  {cfg['etiqueta']:<44} {len(limpo):>6,} en "
                  f"{len(por_concello):>3} concellos", flush=True)

    (destino / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifesto
