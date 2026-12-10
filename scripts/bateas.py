"""
As bateas, do silver ao servido. E a porta que as vixía.

## O que fai

Colle `data/silver/bateas.json` e deixa dúas cousas:

  · `datos/bateas.geojson`, a capa do mapa: os puntos das cuadrículas e os
    polígonos de cultivo no mesmo ficheiro, para que a capa se acenda cunha
    soa petición e non con dúas.
  · `datos/bateas.json`, pequeno, co reconto por concello para a ficha.

## O concello dunha cousa que está no mar

Ningunha batea cae dentro dun concello: están na auga. Así que non se
pregunta «dentro de cal» senón **a cal está máis preto**, e gárdase a
distancia. Iso é o único honesto que se pode dicir: unha batea fronte a
Cambados non é de Cambados, está fronte a Cambados.

O nome do polígono úsase para comprobar, non para asignar. Son nomes de
lugar («Caramiñal E», «Corme B», «Portonovo A») e moitos non son o nome do
concello: Corme é Ponteceso e Portonovo é Sanxenxo. Un cruce por nome
faríao mal e non se decataría ninguén.

## O que a porta comproba

  1. **Que ningunha cuadrícula quede lonxe da costa.** Máis de oito
     quilómetros do concello máis próximo é unha reproxección mal feita.
  2. **Que os tres estados sumen o total**, e que as solicitadas non
     desaparezan. Son corenta e dúas: cadrados que alguén pediu e aínda non
     ten, e que o visor marca «ocupada» igual ca as que teñen batea. Se
     algún día son cero, o máis probable non é que non queden solicitudes,
     senón que volveron sumarse ás boas e a cifra do país inflouse.
  3. **Que a cadea de atribución viaxe co dato**, coa licenza e coas notas
     que impiden lelo mal: que unha concesión é un permiso en vigor e non
     unha batea vista dende o aire, e que unha batea non é de ningún
     concello, está fronte a el.

    python scripts/bateas.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))
from rutas import Datos  # noqa: E402

WEB = Datos()
SILVER = RAIZ / "data" / "silver" / "bateas.json"
CAPA = WEB / "bateas.geojson"
FICHA = WEB / "bateas.json"

# Oito quilómetros. A batea máis afastada da costa está a moito menos, e
# por riba diso o que hai non é unha batea mar adentro: é unha coordenada
# que se reproxectou mal.
RAIA_KM = 8.0


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    if not SILVER.exists():
        print("  x non hai colleita. Córrese con:")
        print("      python -c \"import sys;sys.path.insert(0,'packages/ingest');"
              "from pathlib import Path;"
              "from arquivo_nos_ingest.bateas import ingerir_bateas;"
              "print(ingerir_bateas(Path('.')))\"")
        return 1

    from shapely.geometry import Point, shape
    from shapely.strtree import STRtree

    d = json.loads(SILVER.read_text(encoding="utf-8"))
    cc = json.loads((WEB / "concellos.geojson").read_text(encoding="utf-8"))
    xeos = [shape(f["geometry"]).buffer(0) for f in cc["features"]]
    ines = [f["properties"]["ine"] for f in cc["features"]]
    arbore = STRtree(xeos)
    nomes = {e["ine"]: e["n"] for e in
             json.loads((WEB / "indice.json").read_text(encoding="utf-8"))
             if e.get("tipo") == "concello"}

    fóra: list[str] = []
    por_concello: dict[str, dict] = {}
    trazos = []

    for x in d["cuadriculas"]:
        p = Point(x["lon"], x["lat"])
        i = arbore.nearest(p)
        km = xeos[i].distance(p) * 111
        ine = ines[i]
        if km > RAIA_KM:
            fóra.append(f"{x.get('rexistro') or x.get('poligono')}: a "
                        f"{km:.0f} km do concello máis próximo")
            continue
        c = por_concello.setdefault(ine, {"n": 0, "concesion": 0,
                                          "solicitadas": 0, "libres": 0,
                                          "poligonos": []})
        c["n"] += 1
        c[{"concesion": "concesion", "solicitada": "solicitadas",
           "libre": "libres"}[x["estado"]]] += 1
        if x["poligono"] and x["poligono"] not in c["poligonos"]:
            c["poligonos"].append(x["poligono"])
        trazos.append({
            "type": "Feature",
            "properties": {
                "ine": ine,
                "e": x["estado"],
                # O nome propio só o teñen as que teñen concesión. Unha
                # cuadrícula libre ou pedida é un sitio, non unha batea, e
                # non se lle pon nome.
                "n": x["nome"],
                "r": x["rexistro"],
                "p": x["poligono"],
                "c": x["cuadricula"],
                "s": x["subtipo"],
            },
            "geometry": {"type": "Point",
                         "coordinates": [round(x["lon"], 5),
                                         round(x["lat"], 5)]},
        })

    for pol in d["poligonos"]:
        trazos.append({
            "type": "Feature",
            # O polígono si ten nome propio, e é o seu: «Cambados C». Vai
            # en «n» porque é o nome do elemento; as cuadrículas levan o do
            # seu polígono en «p», que é onde están, non como se chaman.
            "properties": {"n": pol["poligono"], "area": 1},
            "geometry": {"type": "Polygon",
                         "coordinates": [[[round(a, 5), round(b, 5)]
                                          for a, b in anel]
                                         for anel in pol["aneis"]]},
        })

    for v in por_concello.values():
        v["poligonos"].sort()

    cabeceira = {
        "actualizado": d["actualizado"],
        "fonte": d["fonte"],
        "autoridade": d["autoridade"],
        "url": d["url"],
        "licenza": d["licenza"],
        "atribucion": d["atribucion"],
        "nota": d["nota"],
        "nota_concello": "Ningunha batea está dentro dun concello: están no "
                         "mar. Asígnase a cal está máis preto, e iso é o que "
                         "se di, «fronte a», e non «de».",
        "nota_estados": d["nota_estados"],
        "total": d["total"],
        "concesion": d["concesion"],
        "solicitadas": d["solicitadas"],
        "libres": d["libres"],
    }

    CAPA.write_text(json.dumps(
        {**cabeceira, "type": "FeatureCollection", "features": trazos},
        ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    FICHA.write_text(json.dumps(
        {**cabeceira, "por_concello": por_concello},
        ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    mb = CAPA.stat().st_size / 1024 / 1024
    print(f"  {d['total']:,} cuadrículas · {d['concesion']:,} con concesión · "
          f"{d['solicitadas']} pedidas · {d['libres']:,} libres · "
          f"{len(d['poligonos'])} polígonos de cultivo")
    print(f"  fronte a {len(por_concello)} concellos · capa de {mb:.1f} MB")
    rank = sorted(por_concello.items(), key=lambda kv: -kv[1]["concesion"])[:3]
    for ine, v in rank:
        print(f"      {nomes.get(ine, ine)}: {v['concesion']:,} con concesión "
              f"de {v['n']:,}")

    fallos = list(fóra[:6])
    if d["concesion"] + d["solicitadas"] + d["libres"] != d["total"]:
        fallos.append("os tres estados non dan o total")
    # As solicitadas son as que o visor marca «ocupada» sen dar nin nome nin
    # rexistro. Se algún día son cero pode ser certo, pero tamén pode ser
    # que se deixasen de distinguir e volvan estar sumadas coas boas.
    if d["solicitadas"] == 0:
        fallos.append("ningunha solicitada: ou o visor deixou de marcalas "
                      "ou volveron contarse coas que teñen concesión")
    if len(trazos) - len(d["poligonos"]) != d["total"] - len(fóra):
        fallos.append("perdéronse cuadrículas polo camiño sen dicilo")
    for chave in ("atribucion", "licenza", "nota", "autoridade", "url"):
        if not (cabeceira.get(chave) or "").strip():
            fallos.append(f"falta «{chave}»: sen iso o dato non se pode "
                          f"publicar coa súa cita")
    if mb > 3:
        fallos.append(f"{mb:.1f} MB é demasiado para unha capa")
    if fallos:
        print()
        for f in fallos:
            print(f"  ✗ {f}")
        return 1
    print("\n  ✓ as bateas poden debuxarse, coa súa cita e sen dicir de quen "
          "son")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
