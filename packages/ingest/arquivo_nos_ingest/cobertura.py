"""
Sondaxe de cobertura real das ortofotos históricas (ADR-0006).

O WMS pnoa-historico do IGN publica ~33 capas de época, pero a cobertura de
cada unha é PARCIAL: cada voo cubriu unha parte de España. A única maneira
honesta de saber que anos existen sobre Galicia é preguntarllo ao servizo
con peticións GetMap reais, punto a punto.

Este módulo sonda cada capa sobre unha rede de puntos repartidos por Galicia
(costa e interior, norte e sur) e escribe unha matriz de cobertura. A liña
temporal da aplicación xerase DESDE esa matriz: ningún ano entra na interface
sen ter demostrado que devolve imaxe.
"""

from __future__ import annotations

import concurrent.futures as cf
import datetime as dt
import json
from dataclasses import dataclass
from pathlib import Path

import httpx

UA = "ArquivoNos/0.1 (proxecto de memoria territorial de Galicia; contacto: https://arquivonos.com)"
WMS = "https://www.ign.es/wms/pnoa-historico"

# Rede de sondaxe: 10 puntos que cobren as catro provincias, costa e interior.
# Se unha capa devolve imaxe nalgún deles, existe voo sobre Galicia.
PUNTOS = {
    "a-coruna": (-8.41, 43.36),
    "santiago": (-8.54, 42.88),
    "fisterra": (-9.26, 42.91),      # Costa da Morte
    "ferrol": (-8.23, 43.48),
    "lugo": (-7.55, 43.01),
    "viveiro": (-7.59, 43.66),       # A Mariña
    "o-courel": (-7.19, 42.60),      # montaña oriental
    "ourense": (-7.86, 42.34),
    "vigo": (-8.72, 42.23),
    "vilagarcia": (-8.77, 42.59),    # Ría de Arousa
}

# Todas as capas de época do GetCapabilities (auditoría 2026-07-28),
# excluíndo as que non son de Galicia por definición (CampoCartagena) e as
# utilitarias (infoVuelos, mosaicos de vuelo).
CAPAS = [
    ("AMS_1956-1957", 1956, "Voo americano (serie B)"),
    ("Interministerial_1973-1986", 1975, "Voo interministerial"),
    ("Nacional_1981-1986", 1983, "Voo nacional"),
    ("OLISTAT", 1998, "Voo OLISTAT"),
    ("SIGPAC", 2003, "Voo SIGPAC"),
    ("PNOA2004", 2004, "PNOA 2004"),
    ("PNOA2005", 2005, "PNOA 2005"),
    ("PNOA2006", 2006, "PNOA 2006"),
    ("PNOA2007", 2007, "PNOA 2007"),
    ("PNOA2008", 2008, "PNOA 2008"),
    ("PNOA2009", 2009, "PNOA 2009"),
    ("PNOA2010", 2010, "PNOA 2010"),
    ("PNOA2011", 2011, "PNOA 2011"),
    ("PNOA2012", 2012, "PNOA 2012"),
    ("PNOA2013", 2013, "PNOA 2013"),
    ("PNOA2014", 2014, "PNOA 2014"),
    ("PNOA2015", 2015, "PNOA 2015"),
    ("PNOA2016", 2016, "PNOA 2016"),
    ("PNOA2017", 2017, "PNOA 2017"),
    ("PNOA2018", 2018, "PNOA 2018"),
    ("PNOA2019", 2019, "PNOA 2019"),
    ("PNOA2020", 2020, "PNOA 2020"),
    ("PNOA2021", 2021, "PNOA 2021"),
    ("PNOA2022", 2022, "PNOA 2022"),
    ("PNOA2023", 2023, "PNOA 2023"),
    ("PNOA2024", 2024, "PNOA 2024"),
]

# Unha tesela JPEG baleira (branca ou negra) comprímese moitísimo. Unha
# ortofoto real de 256×256 anda polos 8-40 KB. O limiar de 5 KB separa as
# dúas poboacións con folgura nas probas feitas.
LIMIAR_BYTES = 5_000
TAMANO = 256
MEDIO_LADO = 0.012   # ~1 km de lado en Galicia


@dataclass
class Sonda:
    capa: str
    punto: str
    bytes: int
    con_imaxe: bool
    http: int


def _sondar(cliente: httpx.Client, capa: str, punto: str, lon: float, lat: float) -> Sonda:
    bbox = f"{lon - MEDIO_LADO},{lat - MEDIO_LADO},{lon + MEDIO_LADO},{lat + MEDIO_LADO}"
    try:
        r = cliente.get(
            WMS,
            params={
                "service": "WMS", "version": "1.3.0", "request": "GetMap",
                "layers": capa, "styles": "", "format": "image/jpeg",
                "crs": "CRS:84", "bbox": bbox,
                "width": TAMANO, "height": TAMANO, "exceptions": "INIMAGE",
            },
        )
        e_imaxe = r.headers.get("content-type", "").startswith("image/")
        return Sonda(capa, punto, len(r.content),
                     r.status_code == 200 and e_imaxe and len(r.content) > LIMIAR_BYTES,
                     r.status_code)
    except Exception:
        return Sonda(capa, punto, 0, False, 0)


def sondar_todo(paralelismo: int = 10) -> list[Sonda]:
    tarefas = [
        (capa, punto, lon, lat)
        for capa, _, _ in CAPAS
        for punto, (lon, lat) in PUNTOS.items()
    ]
    with httpx.Client(timeout=60.0, headers={"User-Agent": UA}) as cliente:
        with cf.ThreadPoolExecutor(max_workers=paralelismo) as pool:
            return list(
                pool.map(lambda t: _sondar(cliente, *t), tarefas)
            )


def construir_matriz(raiz: Path) -> dict:
    """Sonda todo e escribe a matriz de cobertura a bronze e a silver."""
    instante = dt.datetime.now(dt.timezone.utc)
    sondas = sondar_todo()

    matriz: dict[str, dict] = {}
    for capa, ano, etiqueta in CAPAS:
        do_nivel = [s for s in sondas if s.capa == capa]
        con = sorted(s.punto for s in do_nivel if s.con_imaxe)
        matriz[capa] = {
            "ano": ano,
            "etiqueta": etiqueta,
            "puntos_con_imaxe": con,
            "puntos_sondados": len(do_nivel),
            "cobertura": round(len(con) / len(do_nivel), 2) if do_nivel else 0.0,
        }

    doc = {
        "sondado_o": instante.isoformat(timespec="seconds"),
        "wms": WMS,
        "limiar_bytes": LIMIAR_BYTES,
        "puntos": {k: {"lon": v[0], "lat": v[1]} for k, v in PUNTOS.items()},
        "capas": matriz,
        "sondas": [
            {"capa": s.capa, "punto": s.punto, "bytes": s.bytes,
             "con_imaxe": s.con_imaxe, "http": s.http}
            for s in sondas
        ],
    }

    bronze = raiz / "data" / "bronze" / "ign-pnoa-historico" / instante.strftime(
        "%Y-%m-%dT%H%M%SZ"
    )
    bronze.mkdir(parents=True, exist_ok=True)
    (bronze / "cobertura.json").write_text(
        json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    # Silver para a aplicación: só capas con ALGUNHA cobertura, coa lista de
    # puntos onde a hai, para poder avisar por zona.
    web = raiz / "apps" / "web" / "public" / "datos"
    web.mkdir(parents=True, exist_ok=True)
    epocas = [
        {
            "capa": capa,
            "ano": m["ano"],
            "etiqueta": m["etiqueta"],
            "cobertura": m["cobertura"],
            "puntos": m["puntos_con_imaxe"],
        }
        for capa, m in matriz.items()
        if m["puntos_con_imaxe"]
    ]
    epocas.sort(key=lambda e: e["ano"])
    (web / "epocas.json").write_text(
        json.dumps(
            {"sondado_o": instante.date().isoformat(), "epocas": epocas,
             "atribucion": "CC BY 4.0 scne.es"},
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return doc
