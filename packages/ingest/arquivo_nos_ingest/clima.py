"""
Memoria climática: o tempo que fixo, desde 1930.

Este conector existe porque a meteoroloxía estaba bloqueada por unha razón
tonta: as dúas fontes obvias piden clave. MeteoGalicia e AEMET
esixen autoalta, e Open-Meteo, que non pide nada, **prohibe o uso comercial**
na súa capa gratuíta — o mesmo motivo polo que se rexeitou a capa de espazos
protexidos da Xunta (ADR-0043). Coller a que non pide clave e mirar para outro
lado sería incoherente.

A saída é o GHCN-Daily da NOAA: **dominio público**, sen clave, sen límite de
uso, e con series que chegan a 1930 na Coruña. Non hai contrapartida agochada:
é o arquivo climático de referencia mundial.

**Isto non é o tempo que vai facer.** É o que fixo, que é o que lle interesa
a unha plataforma de memoria: o día máis quente rexistrado, o ano máis
chuvioso, canto cambiou a temperatura media nun século. §5 pedía unha lente
AGORA para o tempo real; isto é o contrario e por iso vai en MEMORIA.

**Seis estacións para 313 concellos.** Non se reparte por concello nin se
interpola: dise a que estación pertence cada dato e a que distancia está. Unha
serie de 96 anos medida nun sitio non se converte en 313 series inventando o
que pasou nos outros 312.

Unidades: o GHCN dá décimas de grao e décimas de milímetro. Divídese por 10
aquí, unha soa vez, para que ninguén o volva facer despois.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
from collections import defaultdict
from pathlib import Path

import httpx

from .fontes import RexistroFontes, fonte_utilizable

FONTE_ID = "noaa-ghcn"
UA = ("ArquivoNos/0.1 (proxecto de memoria territorial de Galicia; "
      "contacto: https://arquivonos.com)")
DATOS = "https://www.ncei.noaa.gov/access/services/data/v1"

# As estacións españolas dentro de Galicia, coas súas coordenadas reais do
# ficheiro `ghcnd-stations.txt`. Ourense (Instituto) inclúese aínda que
# rematase en 1969: precisamente por iso conta como memoria.
ESTACIONS = [
    {"id": "SPE00119711", "n": "A Coruña", "lat": 43.3669, "lon": -8.4192, "desde": 1930},
    {"id": "SPE00119720", "n": "A Coruña / Alvedro", "lat": 43.3067, "lon": -8.3719, "desde": 1971},
    {"id": "SPE00119729", "n": "Santiago de Compostela / Labacolla", "lat": 42.8878, "lon": -8.4106, "desde": 1943},
    {"id": "SPE00120260", "n": "Lugo / Rozas", "lat": 43.1153, "lon": -7.4558, "desde": 1951},
    {"id": "SPE00120368", "n": "Ourense", "lat": 42.3278, "lon": -7.8603, "desde": 1960},
    {"id": "SPE00120377", "n": "Ourense (Instituto)", "lat": 42.3331, "lon": -7.8631, "desde": 1952},
]


def _tramos(desde: int, ata: int, anos: int = 15):
    """O servizo corta as respostas moi longas: pídese por tramos."""
    a = desde
    while a <= ata:
        b = min(a + anos - 1, ata)
        yield a, b
        a = b + 1


def asignar_estacions(raiz: Path) -> dict[str, dict]:
    """A que estación mirar desde cada concello, e a que distancia está.

    Isto NON é interpolar. É dicirlle a alguén de Ribadeo que a serie longa
    máis próxima está a 90 km, en Lugo, para que saiba canto vale para el.
    A distancia é o dato honesto: sen ela, un número parece local e non o é.
    """
    import math

    web = raiz / "apps" / "web" / "public" / "datos"
    clima = json.loads((web / "clima.json").read_text(encoding="utf-8"))
    concellos = json.loads((web / "concellos.geojson").read_text(encoding="utf-8"))
    centroides = json.loads((web / "centroides.json").read_text(encoding="utf-8"))

    def km(lat1, lon1, lat2, lon2):
        r = 6371.0
        dlat, dlon = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
        a = (math.sin(dlat / 2) ** 2
             + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2))
             * math.sin(dlon / 2) ** 2)
        return 2 * r * math.asin(math.sqrt(a))

    por_concello = {}
    for f in concellos["features"]:
        pr = f["properties"]
        c = centroides.get(pr["uri"])
        if not c:
            continue
        mellor = min(
            clima["estacions"],
            key=lambda e: km(c["lat"], c["lon"], e["lat"], e["lon"]),
        )
        por_concello[pr["ine"]] = {
            "est": mellor["id"],
            "km": round(km(c["lat"], c["lon"], mellor["lat"], mellor["lon"])),
        }
    clima["por_concello"] = por_concello
    (web / "clima.json").write_text(
        json.dumps(clima, ensure_ascii=False, separators=(",", ":")), encoding="utf-8"
    )
    return por_concello


def ingerir_clima(raiz: Path, rexistro: RexistroFontes | None = None) -> dict:
    rexistro = rexistro or RexistroFontes.cargar()
    fonte_utilizable(rexistro[FONTE_ID])

    instante = dt.datetime.now(dt.timezone.utc)
    destino = raiz / "data" / "bronze" / FONTE_ID / instante.strftime("%Y-%m-%dT%H%M%SZ")
    destino.mkdir(parents=True, exist_ok=True)
    ata = instante.year - 1

    saida = []
    with httpx.Client(timeout=300.0, follow_redirects=True,
                      headers={"User-Agent": UA}) as c:
        for est in ESTACIONS:
            filas: list[dict] = []
            for a, b in _tramos(est["desde"], ata):
                r = c.get(DATOS, params={
                    "dataset": "daily-summaries", "stations": est["id"],
                    "startDate": f"{a}-01-01", "endDate": f"{b}-12-31",
                    "dataTypes": "TMAX,TMIN,PRCP", "format": "json", "units": "metric",
                })
                r.raise_for_status()
                try:
                    filas.extend(r.json())
                except ValueError:
                    continue
            (destino / f"{est['id']}.json").write_text(
                json.dumps(filas, ensure_ascii=False), encoding="utf-8"
            )

            # Agregado anual. Un só ano incompleto non se descarta en silencio:
            # gárdase cantos días ten, para que quen o lea poida decidir.
            por_ano: dict[int, dict] = defaultdict(
                lambda: {"tmax": [], "tmin": [], "prcp": [], "dias": 0}
            )
            extremos = {"quente": None, "frio": None, "chuvia": None}
            for f in filas:
                try:
                    ano = int(f["DATE"][:4])
                except (KeyError, ValueError):
                    continue
                caixa = por_ano[ano]
                caixa["dias"] += 1
                # `units=metric` xa devolve graos e milímetros, pero o servizo
                # non sempre o respecta nas series vellas: compróbase o rango.
                for chave, campo in (("tmax", "TMAX"), ("tmin", "TMIN"), ("prcp", "PRCP")):
                    bruto = f.get(campo)
                    if bruto in (None, ""):
                        continue
                    try:
                        v = float(bruto)
                    except ValueError:
                        continue
                    if campo != "PRCP" and abs(v) > 60:
                        v /= 10          # veu en décimas de grao
                    if campo == "PRCP" and v > 500:
                        v /= 10          # veu en décimas de milímetro
                    caixa[chave].append(v)
                    if campo == "TMAX" and (extremos["quente"] is None or v > extremos["quente"][1]):
                        extremos["quente"] = (f["DATE"], v)
                    if campo == "TMIN" and (extremos["frio"] is None or v < extremos["frio"][1]):
                        extremos["frio"] = (f["DATE"], v)
                    if campo == "PRCP" and (extremos["chuvia"] is None or v > extremos["chuvia"][1]):
                        extremos["chuvia"] = (f["DATE"], v)

            serie = []
            for ano in sorted(por_ano):
                v = por_ano[ano]
                if v["dias"] < 300:
                    continue          # ano incompleto: non entra na serie
                medias = v["tmax"] + v["tmin"]
                serie.append({
                    "a": ano,
                    "t": round(sum(medias) / len(medias), 1) if medias else None,
                    "tx": round(max(v["tmax"]), 1) if v["tmax"] else None,
                    "tn": round(min(v["tmin"]), 1) if v["tmin"] else None,
                    "p": round(sum(v["prcp"])) if v["prcp"] else None,
                })

            saida.append({
                **{k: est[k] for k in ("id", "n", "lat", "lon")},
                "anos": [serie[0]["a"], serie[-1]["a"]] if serie else None,
                "serie": serie,
                "extremos": {
                    k: {"data": v[0], "valor": round(v[1], 1)} if v else None
                    for k, v in extremos.items()
                },
                "dias_medidos": sum(v["dias"] for v in por_ano.values()),
            })
            print(f"    {est['n']:36} {len(serie):>3} anos completos · "
                  f"{sum(v['dias'] for v in por_ano.values()):>6,} días", flush=True)

    web = raiz / "apps" / "web" / "public" / "datos"
    (web / "clima.json").write_text(json.dumps({
        "actualizado": instante.date().isoformat(),
        "fonte": "GHCN-Daily · NOAA National Centers for Environmental Information",
        "atribucion": "Menne, M.J. et al. (2012), Global Historical Climatology "
                      "Network - Daily (GHCN-Daily), NOAA NCEI",
        "url_fonte": "https://www.ncei.noaa.gov/products/land-based-station/"
                     "global-historical-climatology-network-daily",
        "clase_evidencia": "dato_oficial",
        "nota": "Seis estacións, non 313 concellos: unha serie medida nun sitio "
                "non se converte en 313 inventando o que pasou nos outros. Cada "
                "ficha di a que estación pertence e a que distancia está.",
        "nota_anos": "Só entran os anos con 300 días medidos ou máis. Un ano a "
                     "medias daría un récord falso.",
        "estacions": saida,
    }, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    asignacion = asignar_estacions(raiz)

    manifesto = {
        "fonte": FONTE_ID,
        "ingerido_o": instante.isoformat(timespec="seconds"),
        "estacions": len(saida),
        "concellos_asignados": len(asignacion),
        "anos_totais": sum(len(e["serie"]) for e in saida),
        "dias_totais": sum(e["dias_medidos"] for e in saida),
        "sha256": {
            p.name: hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(destino.glob("*.json"))
        },
    }
    (destino / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return manifesto
