"""
As bateas das rías, unha por unha.

## Que é isto

O mexillón das rías críase enriba duns armazóns de madeira fondeados nelas:
as **bateas**. Non son un dato económico agregado nin unha estatística de
campaña. Son obxectos, teñen nome propio, número de rexistro e un cadrado de
mar asignado.

(Non se di aquí canto se produce nin que posto ocupa Galicia en Europa: esa
cifra non vén desta fonte e sen fonte non se escribe, nin sequera nun
comentario.)

O visor oficial de Pesca de Galicia serve exactamente iso: as cuadrículas
dos polígonos de cultivo, cales están ocupadas e por que establecemento.

## Como se pide

Non hai descarga nin API documentada: hai un visor que fala co seu propio
servidor. Dúas chamadas, e as dúas piden o testemuño de sesión de Spring
(`_csrf`) que vai nun campo agochado de calquera páxina do sitio.

    GET  /ubicacion-cuadriculas          → colle a cookie e o `_csrf`
    POST /ubicacion-cuadriculas/cargar-mapa       → 5.171 cuadrículas
    POST /ubicacion-cuadriculas/cargar-poligonos  → 67 polígonos

O corpo do POST é o filtro do visor, baleiro para pedilo todo. Sen o
`X-CSRF-TOKEN` responde 403, e o token vai amarrado á cookie: hai que
gardar as dúas cousas da mesma sesión.

## Dúas cousas que hai que saber do dato

**As coordenadas veñen en UTM 29N (EPSG:25829) e como cadeas de texto.**
Reproxéctanse aquí a coordenadas xeográficas, e compróbase que caian dentro
do rectángulo de Galicia: unha reproxección mal feita non falla, dá o
Atlántico central.

**O texto vén roto do servidor.** «Concesión» chega como `Concesi� n`,
co carácter de substitución xa dentro dos bytes: non é un erro de lectura
noso, é que se serializou mal alí. O vocabulario é pechado (tres subtipos e
tres tipos de permiso), así que se repara por lista explícita e o que non
estea nela pasa tal cal e a porta avisa. Repárase o que se sabe; non se
adiviña o que non.

## Tres estados, e non dous

O visor marca `ocupada` e nós contamos por aí ata que as contas non
cadraron: **3.713 ocupadas pero só 3.671 con nome, rexistro e permiso**. As
corenta e dúas que faltaban levan `isSolicitada` e nada máis. Non son
bateas: son cadrados de mar que alguén pediu e aínda non ten.

Así que se serven tres estados e non dous:

  · **concesión**, coa batea, o seu nome propio e o seu número de rexistro
  · **solicitada**, pedida e aínda non concedida
  · **libre**, sitio autorizado sen ocupar

Meter as corenta e dúas nas boas sería inflar a cifra do país en corenta e
dúas bateas que non existen.

## O que se pode dicir e o que non

Unha cuadrícula con concesión é un permiso en vigor, non unha batea vista
dende o aire hoxe.
"""

from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path

import httpx

from .fontes import RexistroFontes, fonte_utilizable

FONTE_ID = "bateas-pescadegalicia"
BASE = "https://www.pescadegalicia.gal"
VISOR = f"{BASE}/ubicacion-cuadriculas"
UA = ("ArquivoNos/0.1 (atlas de memoria territorial de Galicia, "
      "non commercial; contacto: https://arquivonos.com)")

# O filtro do visor, baleiro: todas as provincias, todas as rías, todos os
# polígonos, ocupadas e baleiras.
TODO = {"provincias": [], "rias": [], "poligonos": [], "cuadricula": "",
        "ocupadas": []}

# O rectángulo de Galicia, coas rías incluídas. Non é para recortar nada: é
# para que unha reproxección mal feita se note no acto en vez de deixar
# cinco mil bateas no medio do Atlántico.
GALICIA = (-9.60, 41.75, -6.65, 43.95)

# ## O texto roto
#
# Chega do servidor co carácter de substitución xa nos bytes. O vocabulario
# é pechado e cóntase: se algún día aparece un valor novo, non se toca e a
# porta avísao.
ARRANXOS = {
    "Concesi�n (10 anos)": "Concesión (10 anos)",
    "Concesi�n experimental (5 anos)": "Concesión experimental (5 anos)",
    "Concesi�n reparqueo (5 anos)": "Concesión reparqueo (5 anos)",
    "Li�a de cultivo": "Liña de cultivo",
}


def _arranxar(t: str | None) -> str | None:
    if not t:
        return None
    t = t.strip()
    return ARRANXOS.get(t, t)


def _sesion(c: httpx.Client) -> str:
    """A cookie e o testemuño, da mesma visita.

    O `_csrf` vai en calquera páxina do sitio, tamén nas que responden 404:
    é Spring Security poñéndoo no formulario de busca da cabeceira. Pídese
    o visor, que é a páxina que corresponde ao dato.
    """
    r = c.get(VISOR)
    m = re.search(r'name="_csrf"\s+value="([^"]+)"', r.text)
    if not m:
        raise RuntimeError(
            "o visor de Pesca de Galicia non trae o campo `_csrf`: ou mudou "
            "a páxina ou respondeu algo que non é a páxina")
    return m.group(1)


def _pedir(c: httpx.Client, ruta: str, token: str, gardar: Path) -> dict:
    r = c.post(f"{VISOR}/{ruta}", json=TODO,
               headers={"X-CSRF-TOKEN": token,
                        "Content-Type": "application/json"})
    r.raise_for_status()
    gardar.write_bytes(r.content)
    return json.loads(r.content.decode("utf-8"))


def ingerir_bateas(raiz: Path, rexistro: RexistroFontes | None = None) -> dict:
    rexistro = rexistro or RexistroFontes.cargar()
    fonte = rexistro[FONTE_ID]
    fonte_utilizable(fonte)

    from pyproj import Transformer
    t = Transformer.from_crs("EPSG:25829", "EPSG:4326", always_xy=True)

    instante = dt.datetime.now(dt.timezone.utc)
    destino = (raiz / "data" / "bronze" / "pescadegalicia-bateas"
               / instante.strftime("%Y-%m-%dT%H%M%SZ"))
    destino.mkdir(parents=True, exist_ok=True)

    with httpx.Client(timeout=180.0, follow_redirects=True,
                      headers={"User-Agent": UA}) as c:
        token = _sesion(c)
        puntos = _pedir(c, "cargar-mapa", token, destino / "cuadriculas.json")
        polis = _pedir(c, "cargar-poligonos", token, destino / "poligonos.json")

    def fóra(lon: float, lat: float) -> bool:
        return not (GALICIA[0] <= lon <= GALICIA[2]
                    and GALICIA[1] <= lat <= GALICIA[3])

    cuadriculas, perdidas, descoñecidos = [], [], set()
    for f in puntos["features"]:
        p = f.get("properties") or {}
        try:
            x, y = (float(p["coordenadaX"]), float(p["coordenadaY"]))
        except (KeyError, TypeError, ValueError):
            perdidas.append(p.get("numRegistro") or "(sen rexistro)")
            continue
        lon, lat = t.transform(x, y)
        if fóra(lon, lat):
            perdidas.append(f"{p.get('numRegistro')}: cae fóra de Galicia")
            continue
        subtipo = _arranxar(p.get("subtipo"))
        permiso = _arranxar(p.get("tipoPermiso"))
        for v in (subtipo, permiso):
            if v and "�" in v:
                descoñecidos.add(v)
        # O estado, que é o que de verdade distingue as tres cousas. O visor
        # marca por igual a que ten batea e a que alguén pediu: aquí non.
        estado = ("solicitada" if p.get("isSolicitada")
                  else "concesion" if p.get("ocupada") else "libre")
        cuadriculas.append({
            "poligono": (p.get("poligono") or "").strip() or None,
            "cuadricula": (p.get("cuadricula") or "").strip() or None,
            "estado": estado,
            # O nome propio da batea. As cuadrículas baleiras non teñen, e
            # por iso non se inventa ningún.
            "nome": (p.get("nombre") or "").strip() or None,
            "rexistro": (p.get("numRegistro") or "").strip() or None,
            "rega": (p.get("codigoRega") or "").strip() or None,
            "subtipo": subtipo,
            "permiso": permiso,
            "lon": round(lon, 6), "lat": round(lat, 6),
        })

    poligonos = []
    for f in polis["features"]:
        g = f.get("geometry") or {}
        if g.get("type") != "Polygon":
            continue
        aneis = []
        for anel in g["coordinates"]:
            fóra_do_anel = False
            saida = []
            for par in anel:
                lon, lat = t.transform(float(par[0]), float(par[1]))
                if fóra(lon, lat):
                    fóra_do_anel = True
                    break
                saida.append([round(lon, 6), round(lat, 6)])
            if fóra_do_anel:
                aneis = []
                break
            aneis.append(saida)
        if not aneis:
            perdidas.append(f"polígono {(f.get('properties') or {}).get('poligono')}")
            continue
        poligonos.append({
            "poligono": ((f.get("properties") or {}).get("poligono") or "").strip(),
            "aneis": aneis,
        })

    conta = {e: sum(1 for x in cuadriculas if x["estado"] == e)
             for e in ("concesion", "solicitada", "libre")}
    # As que teñen concesión teñen nome propio e número de rexistro; se
    # algunha non o ten, o estado está mal repartido e non se serve.
    sen_nome = sum(1 for x in cuadriculas
                   if x["estado"] == "concesion" and not x["nome"])
    if sen_nome:
        raise RuntimeError(
            f"{sen_nome} cuadrículas con concesión non traen nome nin "
            f"rexistro: ou mudou o dato ou o estado está mal repartido")
    doc = {
        "actualizado": instante.date().isoformat(),
        "fonte": fonte.nome,
        "autoridade": fonte.autoridade,
        "url": VISOR,
        "licenza": fonte.licenza.id,
        "atribucion": fonte.licenza.atribucion_obrigatoria,
        "nota": "Unha cuadrícula con concesión é un permiso en vigor, non "
                "unha batea vista dende o aire hoxe.",
        "nota_estados": "O visor marca «ocupada» tanto a que ten batea coma "
                        "a que alguén pediu e aínda non ten. Aquí van á "
                        "parte: as solicitadas non teñen nin nome nin "
                        "número de rexistro, e contalas coas outras sería "
                        "inflar a cifra.",
        "nota_coordenadas": "A fonte dáas en UTM 29N (EPSG:25829) e como "
                            "texto. Reproxéctanse a coordenadas xeográficas "
                            "e compróbase que caian en Galicia.",
        "nota_texto": "O tipo de permiso e o subtipo chegan do servidor co "
                      "carácter de substitución dentro dos bytes. Repáranse "
                      "os catro valores coñecidos e o que non estea na lista "
                      "pasa tal cal.",
        "total": len(cuadriculas),
        "concesion": conta["concesion"],
        "solicitadas": conta["solicitada"],
        "libres": conta["libre"],
        "cuadriculas": cuadriculas,
        "poligonos": poligonos,
    }

    silver = raiz / "data" / "silver" / "bateas.json"
    silver.parent.mkdir(parents=True, exist_ok=True)
    silver.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")

    return {
        "bronce": str(destino),
        "silver": str(silver),
        "cuadriculas": len(cuadriculas),
        **conta,
        "poligonos": len(poligonos),
        "perdidas": perdidas[:8],
        "texto_sen_arranxar": sorted(descoñecidos),
    }
