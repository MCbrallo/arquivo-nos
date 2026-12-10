"""
Catálogo do Patrimonio Cultural de Galicia.

80.010 elementos catalogados: castros, petróglifos, mámoas, cruceiros,
hórreos, muíños, ferrerías, foxos de lobo, pecios, faros.

CAUTELA DELIBERADA
------------------
Este conector ingire hoxe **só agregados por concello e tipoloxía**, non as
coordenadas dos elementos. Non é unha limitación técnica: é unha norma do proxecto. O catálogo inclúe xacementos arqueolóxicos non escavados e
áreas de dispersión de materiais, e publicar as súas coordenadas exactas
facilita o expolio.

Ingerir os puntos exixe antes: (a) decidir que tipoloxías son publicables con
precisión e cales requiren xeneralización espacial, e (b) revisar o réxime de
protección. Está anotado como traballo pendente, non como algo esquecido.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path

import httpx

from .fontes import RexistroFontes, fonte_utilizable

FONTE_ID = "ideg-patrimonio-cultural"
CAPA_CATALOGO = 11
UA = "ArquivoNos/0.1 (proxecto de memoria territorial de Galicia; contacto: https://arquivonos.com)"

# Tipoloxías que NUNCA se publicarán con coordenada precisa aínda que se
# ingiran os puntos. A lista é conservadora a propósito.
TIPOLOXIAS_SENSIBLES = {
    "Xacemento", "Xacemento arqueolóxico", "Xacemento arquelóxico",
    "Xacemento prehistórico", "Xacemento paleolítico", "Xacemento Paleolítico",
    "Xacemento romano", "Xacemento medieval", "Xacemento calcolítico",
    "Xacemento campaniforme", "Xacemento do bronce",
    "Área de dispersión de materiais", "Achado", "Achado arqueolóxico",
    "Referencia arqueolóxica", "Outros xacementos", "Necrópole", "Cista",
    "Sartego", "Mámoa", "Túmulo", "Túmulo/Mámoa", "Mámoa/Túmulo", "Pecio",
}


def _cliente() -> httpx.Client:
    return httpx.Client(timeout=180.0, follow_redirects=True, headers={"User-Agent": UA})


def _agregado(cliente: httpx.Client, base: str, campo: str) -> dict:
    """Reconto agrupado por un campo, resolto polo servidor nunha soa petición."""
    r = cliente.get(
        f"{base}/{CAPA_CATALOGO}/query",
        params={
            "where": "1=1",
            "groupByFieldsForStatistics": campo,
            "outStatistics": json.dumps(
                [{"statisticType": "count", "onStatisticField": "OBJECTID",
                  "outStatisticFieldName": "N"}]
            ),
            "returnGeometry": "false",
            "f": "json",
        },
    )
    r.raise_for_status()
    doc = r.json()
    if "error" in doc:
        raise RuntimeError(f"O servizo rexeitou a consulta: {doc['error']}")
    return doc


def ingerir(raiz: Path, rexistro: RexistroFontes | None = None) -> dict:
    rexistro = rexistro or RexistroFontes.cargar()
    fonte = rexistro[FONTE_ID]
    fonte_utilizable(fonte)          # porta legal

    base = fonte.endpoint
    assert base
    instante = dt.datetime.now(dt.timezone.utc)
    destino = raiz / "data" / "bronze" / fonte.id / instante.strftime("%Y-%m-%dT%H%M%SZ")
    destino.mkdir(parents=True, exist_ok=True)

    with _cliente() as c:
        por_concello = _agregado(c, base, "COD_INE")
        por_tipoloxia = _agregado(c, base, "TIPOLOXIA")

    def _fila(f: dict, chave: str):
        a = f["attributes"]
        return a.get(chave), a.get("N") or 0

    contas: dict[str, int] = {}
    for f in por_concello.get("features", []):
        cod, n = _fila(f, "COD_INE")
        if cod is None:
            continue
        contas[f"{int(float(cod)):05d}"] = int(n)

    tipoloxias: dict[str, int] = {}
    for f in por_tipoloxia.get("features", []):
        tip, n = _fila(f, "TIPOLOXIA")
        tip = (tip or "").strip()
        if tip and tip != "-":
            tipoloxias[tip] = int(n)

    total = sum(contas.values())

    bruto = {"por_concello": por_concello, "por_tipoloxia": por_tipoloxia}
    (destino / "agregados.json").write_text(
        json.dumps(bruto, ensure_ascii=False), encoding="utf-8"
    )

    manifesto = {
        "fonte": fonte.id,
        "autoridade": fonte.autoridade,
        "endpoint": base,
        "capa": CAPA_CATALOGO,
        "ingerido_o": instante.isoformat(timespec="seconds"),
        "alcance": "agregados por concello e tipoloxía; SEN coordenadas (ver §25)",
        "total_elementos": total,
        "concellos_con_patrimonio": len(contas),
        "tipoloxias_distintas": len(tipoloxias),
        "tipoloxias_sensibles_detectadas": sorted(
            t for t in tipoloxias if t in TIPOLOXIAS_SENSIBLES
        ),
        "licenza": {
            "id": fonte.licenza.id,
            "atribucion": fonte.licenza.atribucion_obrigatoria,
            "compartir_igual": fonte.licenza.compartir_igual,
        },
        "sha256": hashlib.sha256((destino / "agregados.json").read_bytes()).hexdigest(),
    }
    (destino / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # Produto silver que consome a interface.
    web = raiz / "apps" / "web" / "public" / "datos"
    web.mkdir(parents=True, exist_ok=True)
    (web / "patrimonio.json").write_text(
        json.dumps(
            {
                "actualizado": instante.date().isoformat(),
                "fonte": fonte.nome,
                "atribucion": fonte.licenza.atribucion_obrigatoria,
                "licenza": fonte.licenza.id,
                "total": total,
                "por_concello": contas,
                "tipoloxias": dict(
                    sorted(tipoloxias.items(), key=lambda kv: -kv[1])
                ),
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    return manifesto


# =============================================================================
# Puntos con coordenada precisa: publicar con precisión só a arquitectura en
# pé e visible; xeneralizar
# ou omitir todo o arqueolóxico. Ver ADR-0014.
# =============================================================================

# Se a tipoloxía contén calquera destas palabras, trátase como ARQUEOLÓXICA e
# NON se publica a súa coordenada. Lista por palabra clave e non por
# enumeración exacta porque o catálogo ten variantes e erratas ("Casto",
# "Xacemento arquelóxico") e unha lista pechada deixaría escapar algunha.
PALABRAS_ARQUEOLOXICAS = (
    "xacemento", "castro", "casto", "mámoa", "mamoa", "túmulo", "tumulo",
    "petróglifo", "petroglifo", "gravado", "rupestre", "dolmen", "menhir",
    "pedrafita", "cista", "necrópole", "necropole", "sartego", "achado",
    "dispersión", "dispersion", "pecio", "calcolítico", "calcolitico",
    "paleolítico", "paleolitico", "neolítico", "neolitico", "bronce",
    "campaniforme", "romano", "asentamento", "cova", "abrigo", "ara",
    "miliario", "inscrición", "inscricion", "referencia", "medieval",
    "prehistórico", "prehistorico", "arqueol",
)


def tipoloxia_publicable(tipoloxia: str | None) -> bool:
    """True se a tipoloxía pode publicarse con coordenada precisa."""
    t = (tipoloxia or "").strip().lower()
    if not t or t == "-":
        # Sen tipoloxía non podemos avaliar o risco: trátase como sensible.
        return False
    return not any(p in t for p in PALABRAS_ARQUEOLOXICAS)


def elemento_publicable(props: dict) -> bool:
    """
    Decide se un elemento do catálogo pode publicarse con coordenada precisa.

    O catálogo ten dúas poboacións moi distintas (comprobado no bronze de
    2026-07-28): 14.312 elementos CON tipoloxía —onde vive case toda a
    arqueoloxía: 4.154 túmulos, 1.628 petróglifos, 1.254 castros— e 65.698
    SEN tipoloxía, que son o catálogo arquitectónico clasificado por nivel de
    protección (capelas, igrexas, casas, pontes, calzadas).

    Regra:
      · con tipoloxía   → decide a tipoloxía (palabras arqueolóxicas fóra)
      · sen tipoloxía   → decide o NOME co mesmo filtro; así "Castro de..."
        ou "Mámoa do..." quedan reservados aínda que veñan sen clasificar.

    O filtro por nome ten falsos positivos (unha "Casa do Castro" que é só
    unha casa nun lugar chamado Castro queda reservada). Asúmese: preferimos
    reservar de máis a expoñer de menos.
    """
    t = (props.get("TIPOLOXIA") or "").strip()
    if t and t != "-":
        return tipoloxia_publicable(t)
    nome = (props.get("NOME") or "").strip().lower()
    if not nome:
        return False
    return not any(p in nome for p in PALABRAS_ARQUEOLOXICAS)


def ingerir_puntos(raiz: Path, rexistro: RexistroFontes | None = None) -> dict:
    """
    Descarga os 80.010 puntos a bronze e promove a silver SÓ os publicables.

    Bronze garda todo (é inmutable e privado do repositorio); silver e a
    interface só reciben a arquitectura visible. Os sensibles quedan contados
    por concello, nunca situados.
    """
    rexistro = rexistro or RexistroFontes.cargar()
    fonte = rexistro[FONTE_ID]
    fonte_utilizable(fonte)

    base = fonte.endpoint
    assert base
    instante = dt.datetime.now(dt.timezone.utc)
    destino = raiz / "data" / "bronze" / fonte.id / (
        instante.strftime("%Y-%m-%dT%H%M%SZ") + "-puntos"
    )
    destino.mkdir(parents=True, exist_ok=True)

    features: list[dict] = []
    peticions: list[dict] = []
    offset = 0
    with _cliente() as c:
        while True:
            r = c.get(
                f"{base}/{CAPA_CATALOGO}/query",
                params={
                    "where": "1=1",
                    "outFields": "NOME,TIPOLOXIA,PROVINCIA,CONCELLO,PARROQUIA,LUGAR,COD_INE,ID_IPAGA,NIVEL",
                    "outSR": "4326",
                    "f": "geojson",
                    "resultOffset": offset,
                    "resultRecordCount": 1000,
                },
            )
            r.raise_for_status()
            doc = json.loads(r.content.decode("utf-8"))
            peticions.append({
                "url": str(r.url), "http": r.status_code, "bytes": len(r.content),
                "sha256": hashlib.sha256(r.content).hexdigest(),
            })
            lote = doc.get("features", [])
            features.extend(lote)
            if len(lote) < 1000:
                break
            # Avánzase polo que DEVOLVE o servizo, non polo que se lle
            # pediu. Cando o ArcGIS do IDEG topa a resposta por debaixo do
            # que se lle pide (fai transferLimit e devolve 1.000 cando lle
            # pides 2.000), sumar o tamaño pedido salta rexistros sen
            # avisar. Xa custou 174.000 parcelas de viñedo, e o peor foi
            # que non deu erro: deu menos dato con cara de estar completo.
            offset += len(lote)
            if offset > 120_000:
                raise RuntimeError("Paxinación desbocada no catálogo de patrimonio")

    (destino / "puntos.geojson").write_text(
        json.dumps({"type": "FeatureCollection", "features": features},
                   ensure_ascii=False),
        encoding="utf-8",
    )

    # --- Silver: só o publicable, partido por concello ----------------------
    # A toponimia, o DOG enteiro e o patrimonio en bruto son entrada da
    # cadea e non os pide ningunha páxina: viven fóra do que se serve
    # (ver scripts/rutas.py).
    web = raiz / "data" / "silver" / "patrimonio"
    web.mkdir(parents=True, exist_ok=True)

    publicables = 0
    reservados = 0
    por_concello: dict[str, list[dict]] = {}
    for f in features:
        p = f.get("properties") or {}
        if not f.get("geometry"):
            continue
        if not elemento_publicable(p):
            reservados += 1
            continue
        publicables += 1
        try:
            ine = f"{int(float(p.get('COD_INE'))):05d}"
        except (TypeError, ValueError):
            continue
        lon, lat = f["geometry"]["coordinates"][:2]
        por_concello.setdefault(ine, []).append({
            "type": "Feature",
            "properties": {
                "n": (p.get("NOME") or "").strip(),
                "t": (p.get("TIPOLOXIA") or "").strip(),
                "pa": (p.get("PARROQUIA") or "").strip(),
                "lu": (p.get("LUGAR") or "").strip(),
            },
            "geometry": {"type": "Point",
                         "coordinates": [round(lon, 5), round(lat, 5)]},
        })

    for ine, feats in por_concello.items():
        (web / f"{ine}.geojson").write_text(
            json.dumps({"type": "FeatureCollection", "features": feats},
                       ensure_ascii=False),
            encoding="utf-8",
        )

    manifesto = {
        "fonte": fonte.id,
        "ingerido_o": instante.isoformat(timespec="seconds"),
        "total_descargados": len(features),
        "publicables_con_coordenada": publicables,
        "reservados_sen_coordenada": reservados,
        "criterio": "ADR-0014: arquitectura visible precisa; arqueoloxía só agregada",
        "concellos_con_ficheiro": len(por_concello),
        "paxinas": len(peticions),
        "licenza": {"id": fonte.licenza.id,
                    "atribucion": fonte.licenza.atribucion_obrigatoria},
    }
    (destino / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return manifesto
