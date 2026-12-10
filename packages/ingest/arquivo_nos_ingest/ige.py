"""
IGE — serie de poboación municipal (criterio de aceptación 5).

Táboa 1558 «Series históricas de poboación» (censos INE + padrón): serie
anual 1981-2025 para os 313 concellos, sen dimensións de sexo/idade.
Sintaxe de selección descuberta experimentalmente (non hai documentación
pública dela):

    /json/datos/1558/9912:{ine}:{ine}...

    9912 → dimensión espazo (admite varios códigos INE encadeados)

Probouse antes a táboa 5310 (Padrón por sexo e idade): só cobre 2002-2022.
A 1558 é estritamente mellor para a serie do panel.

A resposta vén en ISO-8859-1 aínda que non o declare ben; decodifícase
explicitamente.

OBRIGA DE LICENZA (termos propios do IGE): amosar o aviso literal de non
certificación e non modificar os datos. O aviso viaxa no silver para que a
interface non poida esquecelo.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path

import httpx

from .fontes import RexistroFontes, fonte_utilizable

FONTE_ID = "ige-api-datos"
TABOA = 1558
UA = "ArquivoNos/0.1 (proxecto de memoria territorial de Galicia; contacto: https://arquivonos.com)"
LOTE = 80  # concellos por petición: URLs curtas e poucas peticións ao IGE

AVISO_IGE = (
    "Este produto emprega a API de datos do Instituto Galego de Estatística "
    "(IGE), pero non está certificado ou aprobado polo IGE"
)


def _codigos_concello(raiz: Path) -> list[str]:
    """Códigos INE dos 313 concellos, desde o último lote do Place Registry."""
    base = raiz / "data" / "bronze" / "ideg-limites-administrativos"
    lotes = sorted(p for p in base.glob("*") if p.is_dir() and not p.name.endswith("-puntos"))
    if not lotes:
        raise FileNotFoundError("Executa antes: arquivo-nos lugares ingerir")
    fc = json.loads((lotes[-1] / "concellos.geojson").read_text(encoding="utf-8"))
    return sorted(f"{int(f['properties']['CODCONC']):05d}" for f in fc["features"])


def ingerir_poboacion(raiz: Path, rexistro: RexistroFontes | None = None) -> dict:
    rexistro = rexistro or RexistroFontes.cargar()
    fonte = rexistro[FONTE_ID]
    fonte_utilizable(fonte)

    codigos = _codigos_concello(raiz)
    instante = dt.datetime.now(dt.timezone.utc)
    destino = raiz / "data" / "bronze" / "ige-poboacion" / instante.strftime("%Y-%m-%dT%H%M%SZ")
    destino.mkdir(parents=True, exist_ok=True)

    series: dict[str, list[tuple[int, int]]] = {}
    peticions: list[dict] = []

    with httpx.Client(timeout=120.0, headers={"User-Agent": UA}) as c:
        for i in range(0, len(codigos), LOTE):
            lote = codigos[i : i + LOTE]
            sel = "9912:" + ":".join(lote)
            url = f"https://www.ige.gal/igebdt/igeapi/json/datos/{TABOA}/{sel}"
            r = c.get(url)
            r.raise_for_status()
            texto = r.content.decode("iso-8859-1")
            (destino / f"lote-{i // LOTE:02d}.json").write_text(texto, encoding="utf-8")
            peticions.append({
                "url": url, "http": r.status_code, "bytes": len(r.content),
                "sha256": hashlib.sha256(r.content).hexdigest(),
            })
            doc = json.loads(texto)
            for fila in doc["datos"]:
                # [CodTempo, Tempo, CodEspazo, Espazo, DatoN, DatoT]
                ano, cod, dato = fila[0], fila[2], fila[4]
                if dato in (None, ""):
                    continue  # dato ausente: non se inventa un cero
                series.setdefault(cod, []).append((int(ano), int(dato)))

    for cod in series:
        series[cod].sort()

    # Falla en alto se falta algún concello: unha serie incompleta é un feito
    # que ten que ver unha persoa, non un oco silencioso (ADR-0009).
    faltan = sorted(set(codigos) - set(series))
    # E fallar de verdade, non só anotalo. O comentario de aquí enriba dicía
    # «falla en alto» desde a ADR-0009 e o código limitábase a escribir a
    # lista no manifesto e seguir: unha porta documentada que non existía é
    # peor ca non ter porta, porque quen le o código cre que está protexido.
    if faltan:
        raise RuntimeError(
            f"O IGE non devolveu serie para {len(faltan)} concellos "
            f"({faltan[:8]}…). Unha serie de poboación incompleta non se "
            f"serve: ou se arranxa a petición ou se documenta por que ese "
            f"concello non ten serie (ADR-0009)."
        )
    manifesto = {
        "fonte": fonte.id,
        "taboa": TABOA,
        "titulo": "Series históricas de poboación (concellos, 1981-2025)",
        "fonte_orixinal": "IGE-INE. Censos e Padrón municipal",
        "ingerido_o": instante.isoformat(timespec="seconds"),
        "concellos": len(series),
        "faltan": faltan,
        "peticions": peticions,
        "aviso_obrigatorio": AVISO_IGE,
    }
    (destino / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    web = raiz / "apps" / "web" / "public" / "datos"
    web.mkdir(parents=True, exist_ok=True)
    (web / "poboacion.json").write_text(
        json.dumps({
            "actualizado": instante.date().isoformat(),
            "fonte": "IGE, táboa 1558 · Series históricas de poboación (censos e padrón, INE)",
            "aviso": AVISO_IGE,
            "url": f"https://www.ige.gal/igebdt/selector.jsp?COD={TABOA}",
            "series": {cod: pares for cod, pares in sorted(series.items())},
        }, ensure_ascii=False),
        encoding="utf-8",
    )
    return manifesto
