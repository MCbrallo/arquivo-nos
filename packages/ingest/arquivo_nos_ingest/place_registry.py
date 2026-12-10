"""
Galicia Place Registry — ingesta da columna vertebral territorial (§10).

Ingire concellos e parroquias oficiais desde o IDEG á capa BRONZE.

Bronze é inmutable: gárdase a resposta tal cal chegou, co seu hash, a petición
que a produciu e a licenza vixente. A normalización faise despois, en silver,
e nunca sobrescribe o orixinal (§12).
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import httpx

from .fontes import Fonte, RexistroFontes, fonte_utilizable
from .ids import codigo_parroquia, id_lugar

FONTE_ID = "ideg-limites-administrativos"
UA = "ArquivoNos/0.1 (proxecto de memoria territorial de Galicia; contacto: https://arquivonos.com)"


@dataclass(frozen=True)
class Nivel:
    """Un nivel administrativo consultable do MapServer do IDEG."""

    clave: str
    capa: int
    tipo_lugar: str
    esperado: int


NIVEIS = (
    Nivel("provincias", 4, "provincia", 4),
    Nivel("comarcas", 9, "comarca", 53),
    Nivel("concellos", 12, "concello", 313),
    Nivel("parroquias", 18, "parroquia", 3785),
)


def _bronze(raiz: Path, fonte_id: str, instante: dt.datetime) -> Path:
    return raiz / "data" / "bronze" / fonte_id / instante.strftime("%Y-%m-%dT%H%M%SZ")


def _paxinar(
    cliente: httpx.Client, base: str, capa: int, tamano: int = 1000
) -> tuple[list[dict], list[dict]]:
    """
    Descarga todas as entidades dunha capa paxinando con resultOffset.

    Devolve (features, rexistro_de_peticions). O rexistro é o que fai
    auditable a capa bronze: cada páxina queda co seu URL e o seu hash.
    """
    features: list[dict] = []
    peticions: list[dict] = []
    offset = 0

    while True:
        params = {
            "where": "1=1",
            "outFields": "*",
            "outSR": "4326",
            "f": "geojson",
            "resultOffset": offset,
            "resultRecordCount": tamano,
        }
        r = cliente.get(f"{base}/{capa}/query", params=params)
        r.raise_for_status()
        # O servizo declara ISO-8859-1 nalgunhas respostas aínda que o corpo
        # sexa UTF-8 válido: fixamos a decodificación en lugar de confiar.
        texto = r.content.decode("utf-8", errors="strict")
        doc = json.loads(texto)

        peticions.append(
            {
                "url": str(r.url),
                "http": r.status_code,
                "bytes": len(r.content),
                "sha256": hashlib.sha256(r.content).hexdigest(),
                "obtido": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
            }
        )

        lote = doc.get("features", [])
        features.extend(lote)
        if len(lote) < tamano:
            break
        # Avánzase polo que DEVOLVE o servizo, non polo que se lle
        # pediu. Cando o ArcGIS do IDEG topa a resposta por debaixo do
        # que se lle pide (fai transferLimit e devolve 1.000 cando lle
        # pides 2.000), sumar o tamaño pedido salta rexistros sen
        # avisar. Xa custou 174.000 parcelas de viñedo, e o peor foi
        # que non deu erro: deu menos dato con cara de estar completo.
        offset += len(lote)
        if offset > 100_000:  # garda-raís contra un servizo que non remate
            raise RuntimeError(f"Paxinación desbocada na capa {capa}")

    return features, peticions


def _prov_desde_natcode(natcode: str) -> str:
    """
    O NATCODE do IGN ten a forma 3412<PP><MMMMM>:
    '34121500000' → provincia 15 (A Coruña);  '34121515078' → concello 15078.
    A capa de provincias non expón CODPROV, así que derívase de aquí.
    """
    natcode = str(natcode).strip()
    if len(natcode) != 11 or not natcode.isdigit():
        raise ValueError(f"NATCODE inesperado: {natcode!r}")
    return natcode[4:6]


def _clave_lugar(nivel: Nivel, props: dict) -> tuple[str, str]:
    """Devolve (autoridade, codigo) oficial para un lugar. Nunca o nome."""
    if nivel.tipo_lugar == "concello":
        return "ine", f"{int(props['CODCONC']):05d}"
    if nivel.tipo_lugar == "parroquia":
        return "ige", codigo_parroquia(props["CODCONC"], props["CODPARRO"])
    if nivel.tipo_lugar == "provincia":
        return "ine", _prov_desde_natcode(props["NATCODE"])
    if nivel.tipo_lugar == "comarca":
        # CODCOM só é único dentro da provincia (hai un '1' en cada unha),
        # así que a clave estable é provincia + comarca.
        return "ige", f"{int(float(props['CODPROV'])):02d}{int(float(props['CODCOM'])):02d}"
    raise KeyError(f"Sen código oficial utilizable para {nivel.clave}: {list(props)}")


def ingerir(
    raiz: Path,
    niveis: tuple[Nivel, ...] = NIVEIS,
    rexistro: RexistroFontes | None = None,
) -> dict:
    """
    Ingesta completa a bronze. Devolve o manifesto escrito.

    Falla en alto se o reconto real non coincide co esperado: un cambio no
    número de concellos ou parroquias é un feito territorial que ten que
    revisar unha persoa, non algo que absorber en silencio.
    """
    rexistro = rexistro or RexistroFontes.cargar()
    fonte: Fonte = rexistro[FONTE_ID]
    fonte_utilizable(fonte)  # porta legal

    base = fonte.endpoint
    assert base
    instante = dt.datetime.now(dt.timezone.utc)
    destino = _bronze(raiz, fonte.id, instante)
    destino.mkdir(parents=True, exist_ok=True)

    manifesto = {
        "fonte": fonte.id,
        "autoridade": fonte.autoridade,
        "endpoint": base,
        "ingerido_o": instante.isoformat(timespec="seconds"),
        "licenza": {
            "id": fonte.licenza.id,
            "atribucion": fonte.licenza.atribucion_obrigatoria,
            "compartir_igual": fonte.licenza.compartir_igual,
            "url_termos": fonte.licenza.url_termos,
        },
        "niveis": {},
        "discrepancias": [],
    }

    for nivel in niveis:
        features, peticions = _paxinar(cliente=_cliente(), base=base, capa=nivel.capa)

        # Identificadores estables, emitidos aquí e só aquí.
        for f in features:
            autoridade, codigo = _clave_lugar(nivel, f["properties"])
            uri, uid = id_lugar(nivel.tipo_lugar, autoridade, codigo)
            f["properties"]["_gal_uri"] = uri
            f["properties"]["_gal_uuid"] = str(uid)

        uris = {f["properties"]["_gal_uri"] for f in features}
        if len(uris) != len(features):
            raise RuntimeError(
                f"{nivel.clave}: os identificadores emitidos non son únicos "
                f"({len(features)} entidades, {len(uris)} URIs)."
            )

        ruta = destino / f"{nivel.clave}.geojson"
        ruta.write_text(
            json.dumps(
                {"type": "FeatureCollection", "features": features}, ensure_ascii=False
            ),
            encoding="utf-8",
        )

        manifesto["niveis"][nivel.clave] = {
            "capa": nivel.capa,
            "tipo_lugar": nivel.tipo_lugar,
            "entidades": len(features),
            "esperado": nivel.esperado,
            "ficheiro": ruta.name,
            "sha256": hashlib.sha256(ruta.read_bytes()).hexdigest(),
            "peticions": peticions,
        }
        if len(features) != nivel.esperado:
            manifesto["discrepancias"].append(
                f"{nivel.clave}: {len(features)} entidades fronte ás "
                f"{nivel.esperado} esperadas. Revisar antes de promover a silver."
            )

    (destino / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return manifesto


_CLIENTE: httpx.Client | None = None


def _cliente() -> httpx.Client:
    global _CLIENTE
    if _CLIENTE is None:
        _CLIENTE = httpx.Client(
            timeout=120.0, follow_redirects=True, headers={"User-Agent": UA}
        )
    return _CLIENTE
