"""
Adelgaza os derivados que se serven ao navegador (§24).

A sonda `apps/web/scripts/rendemento.mjs` mediu 1,21 MB transferidos na
primeira carga, e atopou dous derroches que non custa nada quitar:

1. **Catorce decimais de coordenada.** As xeometrías viñan do ArcGIS coa
   precisión do dobre flotante: 14,5 decimais de media. O quinto decimal
   xa é un metro; do sexto en diante estamos gastando bytes en describir
   distancias menores que o grosor da liña que despois se debuxa.
   Redondear é seguro para as fronteiras compartidas: dous concellos veciños
   comparten os mesmos vértices, e o mesmo redondeo dálles o mesmo resultado,
   así que non se abren fendas entre eles.

2. **441 kB de titulares da Gazeta que ninguén pediu.** `gazeta.json` traía
   os documentos máis antigos dos 313 concellos na primeira carga, cando só
   se ven ao seleccionar un. Pártese: o resumo queda no ficheiro común e o
   detalle vai a `gazeta/{ine}.json`, que se pide ao pinchar.

Non se simplifica a xeometría (Douglas-Peucker): iso si deforma o litoral e
abre fendas entre concellos veciños. Redondear non deforma nada visible.

    python scripts/adelgazar.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
# ── onde vive cada cousa ─────────────────────────────────────────────────
# `WEB / "toponimia"` non devolve o mesmo ca `WEB / "figuras"`: os tres
# grandes viven fóra do que se serve (ver scripts/rutas.py). Isto resólvese
# aquí para que ningún dos cen sitios que usan `WEB / algo` teña que sabelo.
sys.path.insert(0, str(RAIZ / "scripts"))
from rutas import Datos  # noqa: E402
WEB = Datos()

# 5 decimais ≈ 1,1 m no ecuador. Máis ca dabondo para debuxar fronteiras
# nun mapa que como moito chega a escala de rúa.
DECIMAIS = 5


def redondear(x):
    if isinstance(x, float):
        return round(x, DECIMAIS)
    if isinstance(x, list):
        return [redondear(v) for v in x]
    return x


def adelgazar_geojson(nome: str) -> tuple[int, int, int]:
    """Redondea, e comproba que o redondeo non estragou a xeometría.

    Redondear é seguro para o que se ve, pero non é gratis: dous vértices
    que case se tocaban poden caer no mesmo sitio e crear unha
    autointersección. Pasou con Noia, e o defecto non se notou ata que
    `unary_union` dos 313 concellos petou semanas despois. Agora
    compróbase sempre e repárase co truco estándar (`buffer(0)`), que
    reconstrúe o polígono sen movelo.
    """
    from shapely.geometry import mapping, shape

    ruta = WEB / nome
    antes = ruta.stat().st_size
    doc = json.loads(ruta.read_text(encoding="utf-8"))
    reparadas = 0
    for f in doc["features"]:
        if not f.get("geometry"):
            continue
        f["geometry"]["coordinates"] = redondear(f["geometry"]["coordinates"])
        if f["geometry"]["type"] in ("Polygon", "MultiPolygon"):
            xeo = shape(f["geometry"])
            if not xeo.is_valid:
                arranxada = xeo.buffer(0)
                if not arranxada.is_empty and arranxada.is_valid:
                    f["geometry"] = redondear_dict(mapping(arranxada))
                    reparadas += 1
    ruta.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")),
                    encoding="utf-8")
    return antes, ruta.stat().st_size, reparadas


def partir_gazeta() -> tuple[int, int, int]:
    """Deixa os recontos no ficheiro común e manda o detalle a gazeta/{ine}."""
    ruta = WEB / "gazeta.json"
    antes = ruta.stat().st_size
    doc = json.loads(ruta.read_text(encoding="utf-8"))
    destino = WEB / "gazeta"
    destino.mkdir(exist_ok=True)

    resumo = {}
    escritos = 0
    for ine, d in doc["por_concello"].items():
        detalle = {
            k: d[k] for k in ("mais_antigas", "historicos") if k in d and d[k]
        }
        # ESTA ORDE TEN QUE PODER EXECUTARSE DÚAS VECES.
        # Na primeira pasada os `historicos` están no ficheiro común; na
        # segunda xa non, porque se moveron ao detalle. Se non se len de
        # volta, `n_hist` recalcúlase como `n` e a Gazeta baixa de 108.856 a
        # 46.535 sen que ninguén toque un dato. Pasou dúas veces.
        xa = destino / f"{ine}.json"
        previo = {}
        if xa.exists():
            try:
                previo = json.loads(xa.read_text(encoding="utf-8"))
            except ValueError:
                previo = {}
        if not detalle.get("historicos"):
            for k in ("mais_antigas", "historicos"):
                if previo.get(k) and not detalle.get(k):
                    detalle[k] = previo[k]
        # E o que esta función NON xera, non o borra. Vale para as marcas de
        # ambigüidade (ADR-0101) e vale igual para o que escribe
        # `auditar-relevancia.py`: os vinte e dous concellos cuxo nome é
        # palabra corrente teñen aquí a razón pola que non se lles publica
        # unha cifra, e reconstruír o dicionario de cero levábaa por diante.
        #
        # `mais_antigas` merece unha nota á parte: cando o auditor a deixa
        # baleira iso É o resultado, e non un oco que haxa que encher co que
        # había antes.
        for k in ("reconto_retirado", "por_que", "termos_ambiguos", "retirados"):
            if k in previo:
                detalle[k] = previo[k]
        if previo.get("reconto_retirado"):
            detalle["mais_antigas"] = previo.get("mais_antigas", [])
            detalle["historicos"] = previo.get("historicos", detalle.get("historicos", []))
        if detalle or previo.get("reconto_retirado"):
            (destino / f"{ine}.json").write_text(
                json.dumps(detalle, ensure_ascii=False, separators=(",", ":")),
                encoding="utf-8",
            )
            escritos += 1
        # O resumo garda o que se amosa sen pinchar: canto e onde buscalo.
        #
        # `n_hist` non é un extra: é o que suma o nome actual MÁIS as formas
        # históricas (Arteijo, Finisterre…). O coroplético de MEMORIA e a
        # cifra da portada contan con el, e a primeira versión desta partición
        # deixouno só no detalle: a Gazeta baixou de 108.856 a 46.535 sen que
        # ninguén tocase un dato. Aquí queda, no resumo.
        resumo[ine] = {
            "termo": d.get("termo"),
            "n": d.get("n", 0),
            "n_hist": d.get("n", 0) + sum(
                h.get("n", 0) for h in detalle.get("historicos", [])
            ),
            "consulta": d.get("consulta"),
            "detalle": bool(detalle),
        }
        # E o que non xeramos aquí, non o borramos aquí. `marcar-ambiguos.py`
        # estampa `ambiguo` nos concellos cuxo nome é tamén palabra común
        # («Ordes» leva 27.805 mencións, mil trescentas veces a mediana, e
        # case ningunha fala do concello). Esta función reconstruía o
        # dicionario de cero e levábase as marcas por diante, deixando no
        # ficheiro a nota que promete que as hai. A nota sobrevivía porque
        # vive un nivel máis arriba: dicía «algúns recontos van marcados» ao
        # pé de cero marcas.
        for chave, valor in d.items():
            if chave not in resumo[ine]:
                resumo[ine][chave] = valor

    doc["por_concello"] = resumo
    doc["nota_carga"] = (
        "Os documentos concretos de cada concello están en "
        "/datos/gazeta/{ine}.json e pídense ao seleccionalo."
    )
    ruta.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")),
                    encoding="utf-8")
    return antes, ruta.stat().st_size, escritos


def xeneralizar_lumes(nome: str, tolerancia: float = 0.0005) -> tuple[int, int, float]:
    """Simplifica os perímetros de incendio, que si se poden simplificar.

    Aos concellos NON se lles aplica Douglas-Peucker porque dous veciños
    comparten fronteira e cada un decidiría por separado que vértices tira,
    abrindo fendas. Un incendio non comparte fronteira con ninguén: é un
    polígono illado, e simplificalo só o fai menos rugoso.

    A tolerancia por defecto (0,0005° ≈ 55 m) está por debaixo da precisión
    coa que se cartografía unha área queimada. Compróbase o desvío de área
    e dise: se pasase do 1 %, deixaría de ser un detalle de debuxo.
    """
    from shapely.geometry import mapping, shape

    ruta = WEB / nome
    antes = ruta.stat().st_size
    doc = json.loads(ruta.read_text(encoding="utf-8"))
    area_orixinal = area_nova = 0.0
    for f in doc["features"]:
        if not f.get("geometry"):
            continue
        xeo = shape(f["geometry"])
        area_orixinal += xeo.area
        simple = xeo.simplify(tolerancia, preserve_topology=True)
        if simple.is_empty or not simple.is_valid:
            simple = xeo          # antes deixalo como estaba ca estragalo
        area_nova += simple.area
        f["geometry"] = redondear_dict(mapping(simple))
    ruta.write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")),
                    encoding="utf-8")
    desvio = abs(1 - area_nova / area_orixinal) * 100 if area_orixinal else 0.0
    return antes, ruta.stat().st_size, desvio


def redondear_dict(xeo: dict) -> dict:
    xeo = dict(xeo)
    xeo["coordinates"] = redondear(
        json.loads(json.dumps(xeo["coordinates"]))  # tuplas → listas
    )
    return xeo


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    total_antes = total_despois = 0

    for nome in ("concellos.geojson", "caminos.geojson", "bic.geojson",
                 "concellos-etiquetas.geojson", "museos.geojson",
                 "ocultas.geojson", "eventos.geojson", "lonxas.geojson"):
        if not (WEB / nome).exists():
            continue
        a, d, reparadas = adelgazar_geojson(nome)
        total_antes += a
        total_despois += d
        aforro = (1 - d / a) * 100
        aviso = f"   ⚠ {reparadas} xeometría(s) reparada(s)" if reparadas else ""
        print(f"  {nome:30} {a/1024:8.0f} kB → {d/1024:7.0f} kB   -{aforro:.0f} %{aviso}")

    for nome in ("lume.geojson", "lume-effis.geojson"):
        a, d, desvio = xeneralizar_lumes(nome)
        total_antes += a
        total_despois += d
        print(f"  {nome:30} {a/1024:8.0f} kB → {d/1024:7.0f} kB   "
              f"-{(1-d/a)*100:.0f} %  (desvío de área {desvio:.2f} %)")

    a, d, n = partir_gazeta()
    total_antes += a
    total_despois += d
    print(f"  {'gazeta.json':30} {a/1024:8.0f} kB → {d/1024:7.0f} kB   "
          f"-{(1-d/a)*100:.0f} %  (detalle en {n} ficheiros)")

    print(f"\n  primeira carga: {total_antes/1024:.0f} kB → {total_despois/1024:.0f} kB "
          f"sen comprimir (-{(1-total_despois/total_antes)*100:.0f} %)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
