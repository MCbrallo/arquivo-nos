"""
Entidades de poboación, BIC e Camiños de Santiago.

Tres conectores sobre servizos xa descubertos do IDEG (licenza CC BY-SA
verificada):

· ENTIDADES: 36.190 núcleos oficiais con nome, concello, código do
  nomenclátor e MESMO a poboación 2024 por aldea (POB_2024). O nivel que
  faltaba entre parroquia e casa.
· BIC: os 664 Bens de Interese Cultural con categoría e a súa declaración
  oficial (DOG/BOE). Están declarados publicamente por lei: van con
  coordenada precisa aínda os arqueolóxicos (excepción razoada a ADR-0014).
· CAMIÑOS: os trazados delimitados dos Camiños de Santiago.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import unicodedata
from pathlib import Path

import httpx
from shapely.geometry import mapping, shape

from .fontes import RexistroFontes, fonte_utilizable
from .ids import id_lugar

UA = "ArquivoNos/0.1 (proxecto de memoria territorial de Galicia; contacto: https://arquivonos.com)"
BASE = "https://ideg.xunta.gal/servizos/rest/services/PBA"


def _norm_busca(texto: str) -> str:
    """
    Nome comparable entre fontes da propia Xunta, que non se poñen de acordo:
    a capa de entidades escribe "Coruña, A" (artigo posposto) e
    "Oza-Cesuras" (con guión) onde a de límites di "A Coruña" e
    "Oza-Cesuras"/"Cerdedo Cotobade". Normalízase todo: sen acentos,
    minúsculas, guións como espazos, artigo fóra estea onde estea.
    """
    n = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode().lower().strip()
    n = n.replace("-", " ")
    n = " ".join(n.split())
    for art in (", a", ", o", ", as", ", os"):
        if n.endswith(art):
            n = n[: -len(art)].rstrip(" ,")
            break
    for art in ("a ", "o ", "as ", "os "):
        if n.startswith(art):
            n = n[len(art):]
            break
    return n


def _paxinar(c: httpx.Client, url: str, campos: str, paxina: int = 1000):
    offset = 0
    while True:
        r = c.get(url, params={
            "where": "1=1", "outFields": campos, "outSR": "4326",
            "f": "geojson", "resultOffset": offset, "resultRecordCount": paxina,
        })
        r.raise_for_status()
        doc = json.loads(r.content)
        lote = doc.get("features", [])
        yield r, lote
        if len(lote) < paxina:
            return
        # Avánzase polo que DEVOLVE o servizo, non polo que se lle
        # pediu. Cando o ArcGIS do IDEG topa a resposta por debaixo do
        # que se lle pide (fai transferLimit e devolve 1.000 cando lle
        # pides 2.000), sumar o tamaño pedido salta rexistros sen
        # avisar. Xa custou 174.000 parcelas de viñedo, e o peor foi
        # que non deu erro: deu menos dato con cara de estar completo.
        offset += len(lote)
        if offset > 60_000:
            raise RuntimeError("Paxinación desbocada")


def _mapa_ine(raiz: Path) -> dict[str, str]:
    base = raiz / "data" / "bronze" / "ideg-limites-administrativos"
    lotes = sorted(p for p in base.glob("*") if p.is_dir() and not p.name.endswith("-puntos"))
    fc = json.loads((lotes[-1] / "concellos.geojson").read_text(encoding="utf-8"))
    return {
        _norm_busca(f["properties"]["NAMEUNIT"]): f"{int(f['properties']['CODCONC']):05d}"
        for f in fc["features"]
    }


# Mesmas variantes reais ca en toponimia.py (ADR-0018).
# Ver alias.py: unha soa táboa para todos os conectores (ADR-0055).
from .alias import aplicar as _aplicar_alias


def ingerir_entidades(raiz: Path, rexistro: RexistroFontes | None = None) -> dict:
    rexistro = rexistro or RexistroFontes.cargar()
    fonte = rexistro["ideg-limites-administrativos"]   # mesma autoridade e licenza
    fonte_utilizable(fonte)

    instante = dt.datetime.now(dt.timezone.utc)
    destino = raiz / "data" / "bronze" / "ideg-entidades" / instante.strftime("%Y-%m-%dT%H%M%SZ")
    destino.mkdir(parents=True, exist_ok=True)

    mapa = _mapa_ine(raiz)
    _aplicar_alias(mapa)

    features: list[dict] = []
    with httpx.Client(timeout=180.0, headers={"User-Agent": UA}) as c:
        n_pax = 0
        for r, lote in _paxinar(
            c, f"{BASE}/EntidadesPoboacion_PBA/MapServer/0/query",
            "NOME_LUGAR,CONCELLO,NOMEN_INE,TIPO_ENTID,POB_2024,NOME_ALTER",
        ):
            (destino / f"paxina-{n_pax:03d}.geojson").write_bytes(r.content)
            features.extend(lote)
            n_pax += 1

    por_concello: dict[str, list[dict]] = {}
    indice: list[dict] = []
    sen_casar = 0
    for f in features:
        p = f.get("properties") or {}
        g = f.get("geometry")
        nome = (p.get("NOME_LUGAR") or "").strip()
        if not g or not nome:
            continue
        ine = mapa.get(_norm_busca((p.get("CONCELLO") or "")))
        if not ine:
            sen_casar += 1
            continue
        lon, lat = g["coordinates"][:2]
        cod = str(p.get("NOMEN_INE") or "").strip()
        uri = None
        if cod and cod not in ("0", "None"):
            uri, _ = id_lugar("entidade", "nomenclator", cod)
        # Cero non é o mesmo que non saber.
        #
        # 7.875 das 36.190 entidades non teñen ficha no nomenclátor: son
        # lugares e puntos que o mapa coñece e que o INE non conta por
        # separado. O servizo devólvelles POB_2024 = 0, e iso non quere
        # dicir que non viva ninguén: quere dicir que ninguén os contou.
        #
        # Contándoos, Galicia tería 9.768 aldeas baleiras. Sen contalos son
        # 1.829, que é o que cadra co que publica o IGE. A diferenza son oito
        # mil afirmacións que non se poden facer.
        pob = p.get("POB_2024")
        no_nomenclator = bool(uri)
        por_concello.setdefault(ine, []).append({
            "type": "Feature",
            "properties": {
                "n": nome, "t": (p.get("TIPO_ENTID") or "").strip() or None,
                "p24": (int(pob) if pob not in (None, "") else None)
                       if no_nomenclator else None,
                "uri": uri,
            },
            "geometry": {"type": "Point", "coordinates": [round(lon, 5), round(lat, 5)]},
        })
        # formato compacto [nome, busca, contexto, ine, lon, lat]: 36k filas
        # teñen que viaxar lixeiras (2,5 MB fronte a 6,2 con obxectos)
        indice.append([
            nome, _norm_busca(nome), (p.get("CONCELLO") or "").strip(),
            ine, round(lon, 5), round(lat, 5),
        ])

    if sen_casar > len(features) * 0.01:
        raise RuntimeError(f"Entidades: {sen_casar} sen casar co Place Registry")

    web = raiz / "apps" / "web" / "public" / "datos"
    dir_e = web / "entidades"
    dir_e.mkdir(parents=True, exist_ok=True)
    for old in dir_e.glob("*.geojson"):
        old.unlink()
    for ine, feats in por_concello.items():
        (dir_e / f"{ine}.geojson").write_text(
            json.dumps({"type": "FeatureCollection", "features": feats}, ensure_ascii=False),
            encoding="utf-8",
        )
    # índice secundario PEREZOSO do buscador: 36k nomes cargados só cando a
    # busca principal non abonda (§24: nada disto entra na carga inicial)
    (web / "entidades-indice.json").write_text(
        json.dumps(indice, ensure_ascii=False, separators=(",", ":")),
        encoding="utf-8",
    )

    manifesto = {
        "fonte": "ideg-entidades", "ingerido_o": instante.isoformat(timespec="seconds"),
        "entidades": len(indice), "concellos": len(por_concello),
        "sen_casar": sen_casar,
        "indice_kb": (web / "entidades-indice.json").stat().st_size // 1024,
    }
    (destino / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return manifesto


def ingerir_bic_caminos(raiz: Path, rexistro: RexistroFontes | None = None) -> dict:
    rexistro = rexistro or RexistroFontes.cargar()
    fonte = rexistro["ideg-patrimonio-cultural"]
    fonte_utilizable(fonte)

    instante = dt.datetime.now(dt.timezone.utc)
    destino = raiz / "data" / "bronze" / "ideg-bic-caminos" / instante.strftime("%Y-%m-%dT%H%M%SZ")
    destino.mkdir(parents=True, exist_ok=True)
    web = raiz / "apps" / "web" / "public" / "datos"

    with httpx.Client(timeout=180.0, headers={"User-Agent": UA}) as c:
        # --- BIC (capa 2) ---------------------------------------------------
        bic: list[dict] = []
        for r, lote in _paxinar(
            c, f"{BASE}/Afeccions_PatrimonioCultural/MapServer/2/query",
            "NOME,CONCELLO,LUGAR,CATEGORIA,DISPOSICIO,DATA,DOG,BOE,COD_INE",
        ):
            (destino / "bic.geojson.cru").write_bytes(r.content)
            bic.extend(lote)

        saida_bic = []
        for f in bic:
            p = f.get("properties") or {}
            g = f.get("geometry")
            if not g or not (p.get("NOME") or "").strip():
                continue
            try:
                ine = f"{int(float(p.get('COD_INE'))):05d}"
            except (TypeError, ValueError):
                ine = None
            lon, lat = g["coordinates"][:2]
            def txt(clave: str) -> str | None:
                v = p.get(clave)
                if v in (None, "", 0):
                    return None
                return str(v).strip() or None

            saida_bic.append({
                "type": "Feature",
                "properties": {
                    "n": str(p["NOME"]).strip(),
                    "cat": txt("CATEGORIA"),
                    "lu": txt("LUGAR"),
                    "disp": txt("DISPOSICIO"),
                    "d": txt("DATA"),
                    "ine": ine,
                },
                "geometry": {"type": "Point", "coordinates": [round(lon, 5), round(lat, 5)]},
            })
        (web / "bic.geojson").write_text(
            json.dumps({"type": "FeatureCollection", "features": saida_bic}, ensure_ascii=False),
            encoding="utf-8",
        )

        # --- Camiños de Santiago (capa 16: trazado principal delimitado) ----
        r = c.get(f"{BASE}/Afeccions_PatrimonioCultural/MapServer/16/query", params={
            "where": "1=1", "outFields": "NOME", "outSR": "4326", "f": "geojson",
        })
        r.raise_for_status()
        (destino / "caminos.geojson.cru").write_bytes(r.content)
        cam = json.loads(r.content)
        saida_cam = []
        for f in cam.get("features", []):
            g = f.get("geometry")
            if not g:
                continue
            xeom = shape(g)
            if not xeom.is_valid:
                xeom = xeom.buffer(0)
            simple = xeom.simplify(0.0004, preserve_topology=True)
            saida_cam.append({
                "type": "Feature",
                "properties": {"n": (f["properties"].get("NOME") or "").strip()},
                "geometry": mapping(simple if not simple.is_empty else xeom),
            })
        (web / "caminos.geojson").write_text(
            json.dumps({"type": "FeatureCollection", "features": saida_cam}, ensure_ascii=False),
            encoding="utf-8",
        )

    manifesto = {
        "fonte": "ideg-bic-caminos",
        "ingerido_o": instante.isoformat(timespec="seconds"),
        "bic": len(saida_bic),
        "caminos": len(saida_cam),
        "rutas": sorted({f["properties"]["n"] for f in saida_cam if f["properties"]["n"]}),
        "bic_kb": (web / "bic.geojson").stat().st_size // 1024,
        "caminos_kb": (web / "caminos.geojson").stat().st_size // 1024,
    }
    (destino / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return manifesto
