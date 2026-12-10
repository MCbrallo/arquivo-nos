"""
Os datos do atlas, repartidos en pezas que o navegador pide cando as precisa.

A maqueta levaba os catro megas dentro do HTML, que para ensinar unha idea
vale e para un produto non. Isto parte o mesmo material en ficheiros que se
piden por categoría: quen entra e mira o mapa baixa 300 kB, e só quen abre
Lendas paga os seus 2.757 puntos.

Ningún destes ficheiros se escribe a man. Todos saen do que xa está
colleitado, así que cando unha fonte medra, o atlas enteírase.
"""

from __future__ import annotations

import json
import random
import re
import sys
from collections import Counter
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
# ── onde vive cada cousa ─────────────────────────────────────────────────
# `WEB / "toponimia"` non devolve o mesmo ca `WEB / "figuras"`: os tres
# grandes viven fóra do que se serve (ver scripts/rutas.py). Isto resólvese
# aquí para que ningún dos cen sitios que usan `WEB / algo` teña que sabelo.
sys.path.insert(0, str(RAIZ / "scripts"))
from rutas import Datos  # noqa: E402
WEB = Datos()
SAIDA = WEB / "atlas"
sys.path.insert(0, str(RAIZ / "packages" / "ingest"))

# Os anos de censo e o único deles que non se contou viven en
# `scripts/censo.py`, porque a mesma regra facía falta aquí, en
# `figuras-concello.py` e na porta que comproba as dúas.
from censo import CENSOS, ESTIMADOS, PRIMEIRO_CONTADO, pico as pico_censal  # noqa: E402,F401

# As familias de oficio viven agora en `arquivo_nos_ingest.familias`.
#
# Estaban aquí, e tamén facía falta clasificar en `persoas.py` para escoller
# que sesenta biografías caben na ficha dun concello. Dúas copias da mesma
# táboa desvíanse á primeira: cando esta se ampliou de cincuenta oficios a
# douscentos, o mapa tería seguido a pintar coa vella e a ficha coa nova, e
# a mesma persoa sería «ciencia» nun sitio e nada no outro.
from arquivo_nos_ingest.familias import FAMILIAS  # noqa: E402

# Os topónimos que gardan unha lenda dentro do nome.
MITO = [
    ("moura", r"\bmour[ao]s?\b"),
    ("lobo", r"\blob[ao]s?\b|\blobeir"),
    ("mamoa", r"\bmamo[ai]|\bmedorr|\bmedoñ"),
    ("inferno", r"\binfern"),
    ("tesouro", r"\btesour"),
    ("meiga", r"\bmeig[ao]|\bbrux"),
    ("demo", r"\bdemos?\b"),
    ("encanto", r"\bencant|\btrasn|\bfad[ao]s?\b|\bcompañ[ae]\b"),
]


def familia_do_oficio(o: str | None) -> str | None:
    o = (o or "").lower()
    if not o:
        return None
    for k, v in FAMILIAS.items():
        if o in v:
            return k
    for k, v in FAMILIAS.items():
        if any(t in o for t in v):
            return k
    return None


def espallar(xeo, n: int, rnd: random.Random) -> list[list[float]]:
    """`n` puntos dentro do concello, non arredor del.

    Antes isto era `centroide + random.uniform(-0.035, 0.035)`, é dicir ata
    2,9 km en cada eixe sen mirar onde caían. Medido contra a xeometría
    real: **469 persoas quedaban fóra do seu concello e 158 no mar**. A
    lenda dicía «cada punto é unha persoa no concello onde naceu» e había
    puntos flotando na ría.

    A posición dentro do concello segue sen ser un dato, e a lenda dio: o
    que se sabe é o concello, non a casa. Pero unha dispersión que se sae do
    concello xa non é dispersión, é erro.

    Faise por rexeitamento sobre o cadro do concello. Se un concello é tan
    estreito que non se atopa sitio en cincuenta intentos, dáse o punto
    representativo, que sempre está dentro.
    """
    from shapely.geometry import Point

    x0, y0, x1, y1 = xeo.bounds
    dentro = xeo.representative_point()
    saida = []
    for _ in range(n):
        for _ in range(50):
            # Compróbase **despois** de redondear. Redondear a catro
            # decimais move o punto ata once metros, e un punto sampleado
            # xusto por dentro do linde acaba xusto por fóra. Eran tres de
            # cinco mil, pero tres puntos na ría son tres puntos na ría.
            px = round(rnd.uniform(x0, x1), 4)
            py = round(rnd.uniform(y0, y1), 4)
            if xeo.contains(Point(px, py)):
                saida.append([px, py])
                break
        else:
            saida.append([round(dentro.x, 4), round(dentro.y, 4)])
    return saida


def ler(nome: str):
    return json.loads((WEB / nome).read_text(encoding="utf-8"))


def escribir(nome: str, datos) -> int:
    ruta = SAIDA / nome
    ruta.parent.mkdir(parents=True, exist_ok=True)
    ruta.write_text(json.dumps(datos, ensure_ascii=False, separators=(",", ":")),
                    encoding="utf-8")
    return ruta.stat().st_size // 1024


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    SAIDA.mkdir(parents=True, exist_ok=True)
    random.seed(7)
    from shapely.geometry import shape
    from shapely.ops import unary_union

    idx = ler("indice.json")
    concellos = {e["ine"]: e["n"] for e in idx if e["tipo"] == "concello"}

    # ── 1. O esqueleto: máscara, silueta e centroides ────────────────────
    cc = ler("concellos.geojson")
    xeos = [shape(f["geometry"]).buffer(0) for f in cc["features"]]
    # ## A costa, á resolución que hai
    #
    # Isto simplificaba a 0,0015 graos, que son uns cento vinte metros, e
    # redondeaba a catro decimais. De lonxe non se nota; a zoom de rúa, si:
    # o veo do de fóra entraba na praia por unha recta e comía media
    # ribeira da ortofoto. Vese perfectamente nas rías.
    #
    # A 0,0006 recóllese practicamente todo o detalle que hai: por debaixo
    # diso o reconto de vértices xa non medra (7.009 fronte a 7.043 a
    # 0,0001), porque o límite xa non é esta simplificación senón a do
    # propio `concellos.geojson`. Pasa de 3.053 vértices a 6.919, e o
    # ficheiro non se duplica porque a silueta deixa de escribirse: sácase
    # no navegador dos mesmos aneis, que xa van dentro da máscara.
    pais = unary_union(xeos).buffer(0).simplify(0.0006)
    aneis = []
    for pol in (pais.geoms if pais.geom_type == "MultiPolygon" else [pais]):
        if pol.area < 0.0003:
            continue
        aneis.append([[round(x, 5), round(y, 5)] for x, y in pol.exterior.coords])
    mundo = [[-30, 30], [10, 30], [10, 55], [-30, 55], [-30, 30]]
    escribir("mascara.json", {
        "mask": {"type": "Feature", "properties": {},
                 "geometry": {"type": "Polygon",
                              "coordinates": [mundo] + [list(reversed(a)) for a in aneis]}},
    })

    cent, etiquetas = {}, []
    CIDADES = {"15030", "36057", "32054", "27028", "15078", "36038", "15036"}
    pob_actual = {}
    censos = ler("censos.json")["series"]
    for ine, s in censos.items():
        pares = sorted((a, x if x is not None else y) for a, x, y in
                       zip(s.get("anos", []), s.get("dereito", []), s.get("feito", []))
                       if (x if x is not None else y) is not None and a in CENSOS)
        if pares:
            pob_actual[ine] = pares[-1]
    for f in cc["features"]:
        ine = f["properties"]["ine"]
        pt = shape(f["geometry"]).representative_point()
        cent[ine] = [round(pt.x, 4), round(pt.y, 4)]
        pob = pob_actual.get(ine, (0, 0))[1]
        chanzo = 1 if ine in CIDADES else (2 if pob >= 15000 else 3)
        etiquetas.append([concellos.get(ine, ""), round(pt.x, 4), round(pt.y, 4), chanzo])
    escribir("centroides.json", cent)
    escribir("etiquetas.json", etiquetas)

    # ── 2. As cifras de cada concello, co seu percentil ──────────────────
    def por_c(nome, chave=None, defecto=0):
        try:
            d = ler(nome)
        except (OSError, ValueError):
            return {}
        pc = d.get("por_concello", d)
        saida = {}
        for k, v in pc.items():
            if isinstance(v, dict):
                saida[k] = v.get(chave, defecto) if chave else len(v)
            elif isinstance(v, list):
                saida[k] = len(v)
            else:
                saida[k] = v
        return saida

    fontes = {
        "pat": por_c("patrimonio.json"), "per": por_c("persoas-resumo.json"),
        "gaz": por_c("gazeta.json", "n_hist"), "dog": por_c("dog-resumo.json", "n"),
        "rep": por_c("represion.json", "nadas"), "orl": por_c("oral.json", "n"),
        # O reconto real, non o da mostra. `pezas` está topado en doce, así
        # que contalo daba doce en Santiago (que ten 726), doce en Vigo (que
        # ten 304) e doce na Coruña (que ten 14): os tres coa mesma barra de
        # percentil, «por riba do 92 %», mentres a tarxeta amosaba ao carón a
        # cifra de verdade. Dúas cousas incompatibles na mesma liña.
        "ret": {k: int((v or {}).get("n") or len((v or {}).get("pezas", [])))
                for k, v in ler("europeana-imaxes.json")["por_concello"].items()},
        "img": por_c("imaxes-resumo.json", "n"),
    }
    prov = {f["properties"]["ine"]: (f["properties"].get("provincia") or "")
            for f in cc["features"]}
    gastro = ler("gastronomia.json")["por_concello"]
    ambiguos = {k: v.get("ambiguo") for k, v in ler("gazeta.json")["por_concello"].items()
                if isinstance(v, dict) and v.get("ambiguo")}

    st = {}
    for ine, nome in concellos.items():
        st[ine] = {
            "n": nome, "pr": prov.get(ine, ""),
            "pob": list(pob_actual[ine]) if ine in pob_actual else None,
            "dop": [d["n"] for d in gastro.get(ine, [])],
        }
        for campo, mapa in fontes.items():
            st[ine][campo] = int(mapa.get(ine, 0) or 0)
        if ine in ambiguos:
            st[ine]["amb"] = ambiguos[ine]
    for campo in fontes:
        vals = sorted(int(v.get(campo) or 0) for v in st.values())
        n = len(vals) or 1
        for v in st.values():
            x = int(v.get(campo) or 0)
            v.setdefault("pc", {})[campo] = round(sum(1 for y in vals if y < x) / n, 3)
    escribir("concellos.json", st)

    # series censais, para o sparkline
    series = {}
    for ine, s in censos.items():
        pares = sorted((a, x if x is not None else y) for a, x, y in
                       zip(s.get("anos", []), s.get("dereito", []), s.get("feito", []))
                       if (x if x is not None else y) is not None and a in CENSOS)
        if len(pares) >= 4:
            series[ine] = pares
    escribir("censos.json", series)

    # ── 3. As capas de puntos ────────────────────────────────────────────
    def puntos_dun(nome):
        d = ler(nome)
        s = []
        for ft in d["features"]:
            g = ft.get("geometry") or {}
            if g.get("type") == "Point":
                c = g["coordinates"]
            elif g.get("type") in ("Polygon", "MultiPolygon"):
                c = list(shape(g).representative_point().coords)[0]
            else:
                continue
            pr = ft["properties"]
            s.append([round(c[0], 4), round(c[1], 4),
                      (pr.get("n") or "")[:46], (pr.get("t") or "")[:28]])
        return s

    capas = {}
    for chave, ficheiro in [("ocultas", "ocultas.geojson"), ("bic", "bic.geojson"),
                            ("senlleiras", "senlleiras.geojson"),
                            ("museos", "museos.geojson"), ("lonxas", "lonxas.geojson")]:
        capas[chave] = puntos_dun(ficheiro)

    pat = []
    for f in sorted((WEB / "patrimonio").glob("*.geojson")):
        for ft in json.loads(f.read_text(encoding="utf-8"))["features"]:
            g = ft.get("geometry") or {}
            if g.get("type") != "Point":
                continue
            pr = ft["properties"]
            pat.append([round(g["coordinates"][0], 4), round(g["coordinates"][1], 4),
                        (pr.get("n") or "")[:46], (pr.get("t") or "")[:28]])
    # Mostra estratificada: debuxar 64.000 puntos non se ve mellor, vese peor,
    # e a lenda segue dicindo o total real.
    por_tipo = {}
    for p in pat:
        por_tipo.setdefault(p[3], []).append(p)
    mostra = []
    for t, ps in por_tipo.items():
        cota = max(40, int(len(ps) * 14000 / max(1, len(pat))))
        mostra.extend(random.sample(ps, min(len(ps), cota)))
    capas["patrimonio"] = mostra

    oral = ler("oral.json")["por_concello"]
    pts_oral = []
    xeo_oral = {f["properties"]["ine"]: shape(f["geometry"]).buffer(0)
                for f in cc["features"]}
    for ine, v in oral.items():
        xeo = xeo_oral.get(ine)
        if xeo is None:
            continue
        pezas = (v.get("pezas") or [])[:4]
        sitios = espallar(xeo, len(pezas), random.Random(int(ine)))
        for pz, (px, py) in zip(pezas, sitios):
            # O quinto valor é o número de ficha no APOI: con el, o punto
            # premido pode levar á gravación de verdade, non só nomeala.
            pts_oral.append([px, py,
                             (pz.get("t") or "")[:52],
                             ("recolleu " + pz["inf"]) if pz.get("inf") else "arquivo oral",
                             str(pz.get("id") or "")])
    capas["oral"] = pts_oral

    # Os aeroxeradores entran polo mesmo cano ca todo o demais: son puntos e
    # xa hai quen os debuxe. Van en dúas capas e non nunha porque non é o
    # mesmo un muíño que xira que un que aínda se está a decidir, e
    # confundilos sería dar por feito o que non está feito.
    eol = ler("eolico.json")["aeroxeradores"]
    for chave, estado in (("eolico", "xira"), ("eolico_tram", "en tramitación")):
        capas[chave] = [
            [p[0], p[1], p[2][:46],
             (f"{p[4]:.0f} m de torre" if p[4] else "parque eólico")]
            for p in eol if p[3] == estado
        ]

    # Un ficheiro por capa, e non un con todas.
    #
    # Medido: `capas.json` pesa 1,13 MB e baixábase enteiro ao entrar en
    # Cultura. Pero o 78 % dese peso é `patrimonio`, con 14.272 puntos, e
    # quen acende os 87 museos non precisa os outros catorce mil.
    #
    # Déixase tamén o ficheiro xunto, que dá os recontos sen ter que baixar
    # nada e serve de índice.
    escribir("capas.json", {"capas": {k: len(v) for k, v in capas.items()},
                            "patTotal": len(pat)})
    for nome, puntos in capas.items():
        escribir(f"capas/{nome}.json", {"puntos": puntos})

    # ── 3 bis. Sendas e viñedo ───────────────────────────────────────────
    # As sendas son liñas, non puntos, e o viñedo é mancha por concello.
    # Van á parte para que quen non as abra non pague o seu peso.
    sd = ler("sendas.json")

    def adelgazar(g):
        """A liña que se ve, non a que se mediu.

        O ficheiro orixinal trae as sendas ao detalle do GPS e ocupa sete
        megas. A esa escala ninguén distingue vinte metros, así que se
        simplifica a esa tolerancia e se redondea a cinco decimais. Baixa
        a menos da décima parte e o debuxo é o mesmo.
        """
        s = shape(g).simplify(0.0002, preserve_topology=False)
        return json.loads(json.dumps(s.__geo_interface__), parse_float=lambda x: round(float(x), 5))

    escribir("sendas.json", {
        "n": len(sd["sendas"]),
        "km": round(sum(s["km"] for s in sd["sendas"])),
        "xeo": {"type": "FeatureCollection", "features": [
            {"type": "Feature", "geometry": adelgazar(s["xeo"]),
             "properties": {"n": s["n"], "km": s["km"], "pendente": s["pendente"]}}
            for s in sd["sendas"]]},
    })

    # O ALGa pásase tal cal á carpeta do atlas, para que se pida polo mesmo
    # cano ca todo o demais. Pesa 598 kB e só o baixa quen abra A Fala.
    if (WEB / "fala.json").exists():
        escribir("fala.json", ler("fala.json"))

    # O mapa dialectal do ALPI. Vai polo mesmo cano, e só o baixa quen abra
    # A Fala: 234 kB que non ten por que pagar quen mira o mapa e marcha.
    if (WEB / "alpi.json").exists():
        escribir("alpi.json", ler("alpi.json"))

    vi = ler("vinedo.json")
    escribir("vinedo.json", {
        "por_concello": vi["por_concello"],
        "ha": round(sum(v["ha"] for v in vi["por_concello"].values())),
        "parcelas": sum(v["parcelas"] for v in vi["por_concello"].values()),
        "concellos": len(vi["por_concello"]),
        "nota_metodo": vi["nota_metodo"],
    })

    # ── 4. Persoas por familia de oficio ─────────────────────────────────
    persoas = []
    xeo_de = {f["properties"]["ine"]: shape(f["geometry"]).buffer(0)
              for f in cc["features"]}
    for fp in sorted((WEB / "persoas").glob("*.json")):
        xeo = xeo_de.get(fp.stem)
        if xeo is None:
            continue
        d = json.loads(fp.read_text(encoding="utf-8"))
        xente = [p for p in (d if isinstance(d, list) else d.get("persoas", []))
                 if familia_do_oficio(p.get("ocu"))]
        # Semente fixa por concello: os puntos non poden bailar entre dúas
        # construcións, senón a porta de idempotencia acusa un cambio que
        # non houbo.
        sitios = espallar(xeo, len(xente), random.Random(int(fp.stem)))
        for p, (px, py) in zip(xente, sitios):
            persoas.append([px, py,
                            (p.get("n") or "")[:44], (p.get("ocu") or "")[:26],
                            familia_do_oficio(p.get("ocu")), p.get("nac") or 0,
                            # A referencia á páxina da persoa: o título do
                            # artigo na Galipedia se o ten, e se non o QID.
                            # A etiqueta do mapa liga á persoa de verdade,
                            # non á portada da wiki.
                            p.get("gl") or p.get("q") or ""])
    escribir("persoas.json", persoas)

    # ── 5. Lendas e microtoponimia ───────────────────────────────────────
    pats = [(k, re.compile(v, re.I)) for k, v in MITO]
    # Os destacados xa veñen feitos de `xente destacados`: aquí só se
    # contan, porque a cifra do contador ten que saír do que se serve e non
    # dunha constante que envellece.
    try:
        destacados = json.loads((WEB / "destacados.json").read_text(
            encoding="utf-8"))["lugares"]
    except (OSError, ValueError, KeyError):
        destacados = []

    lendas, micro = [], []
    for f in sorted((WEB / "toponimia").glob("*.geojson")):
        for ft in json.loads(f.read_text(encoding="utf-8"))["features"]:
            g = ft.get("geometry") or {}
            if g.get("type") != "Point":
                continue
            n = ft["properties"].get("n") or ""
            lon, lat = round(g["coordinates"][0], 4), round(g["coordinates"][1], 4)
            micro.append([lon, lat, n[:40]])
            for k, p in pats:
                if p.search(n):
                    lendas.append([k, n[:40], lon, lat])
                    break
    escribir("lendas.json", lendas)
    escribir("micro.json", {"total": len(micro),
                            "pts": random.sample(micro, min(len(micro), 26000))})

    # ── 6. Mapas antigos ─────────────────────────────────────────────────
    mapas = []
    for col in ler("mapoteca.json").get("coleccions", []):
        for m in col.get("mapas", []):
            if not m.get("miniatura"):
                continue
            t = (m.get("titulo") or "")[:80]
            # O ano REAL vive no título; a data do ficheiro é a de subida a
            # Commons e diría que o mapa de Cotton é de 2001.
            mm = re.search(r"\b(1[0-9]{3}|20[0-2][0-9])\b", t)
            mapas.append({
                "t": t, "a": (m.get("autor") or "")[:40],
                "d": mm.group(1) if mm else "",
                "l": (m.get("licenza") or "")[:34],
                "i": m["miniatura"],
                "g": re.sub(r"/(\d+)px-", "/1400px-", m["miniatura"]),
                "c": col.get("coleccion", "")[:44],
            })
    escribir("mapas.json", mapas)

    # ── 6-bis. O que a serie censal conta cando se mira enteira ──────────
    #
    # Isto non é unha táboa: é o achado. 243 dos 306 concellos con serie
    # longa perderon máis do 8 % do seu máximo, e o ano no que máis
    # concellos tocaron teito é 1940, con sesenta. Galicia deixou de medrar
    # en 1960 e desde entón a xente non desapareceu: mudouse.
    longas = {i: s for i, s in series.items() if len(s) >= 8}
    picos_ano: dict[int, int] = {}
    perdas = {}
    for ine, s in longas.items():
        # O máximo sen 1842. Ese ano non contou persoas: contou fogares, e a
        # poboación saíu de multiplicar. Dez concellos tiñan alí o seu máximo
        # e a súa cor no mapa da despoboación medíase contra iso.
        pico = pico_censal(s)
        hoxe = s[-1]
        picos_ano[pico[0]] = picos_ano.get(pico[0], 0) + 1
        # E o punto de partida tamén ten que ser un reconto. «Multiplicou
        # por catro os que tiña en 1842» collía como divisor a mesma cifra
        # multiplicada, así que a proporción saía do coeficiente e non da
        # xente.
        ini = next((p for p in s if p[0] not in ESTIMADOS), s[0])
        perdas[ine] = {
            "pico": pico, "hoxe": hoxe, "ini": ini,
            "perda": round(1 - hoxe[1] / pico[1], 3) if pico[1] else 0,
            "medra": round(hoxe[1] / ini[1], 2) if ini[1] else 0,
        }
    anos = sorted({a for s in longas.values() for a, _ in s})
    galicia = []
    for a in anos:
        vals = [dict(s).get(a) for s in longas.values()]
        vals = [x for x in vals if x]
        if len(vals) > len(longas) * .8:
            galicia.append([a, sum(vals)])
    ordenados = sorted(perdas.items(), key=lambda kv: kv[1]["perda"], reverse=True)
    escribir("demografia.json", {
        "nota": "Serie censal oficial de 1842 a 2021, só anos de censo. "
                "Os concellos con menos de oito censos quedan fóra. "
                f"O ano {min(ESTIMADOS)} non se conta para o máximo: aquel "
                "censo contou fogares e a poboación saíu de multiplicar, "
                f"así que os máximos son do {PRIMEIRO_CONTADO} en diante.",
        # Que anos da serie son estimacións. Vai no dato para que quen a
        # debuxe poida marcalos sen ter que sabelo de memoria.
        "estimados": sorted(ESTIMADOS),
        "concellos": len(longas),
        "picos_por_ano": dict(sorted(picos_ano.items())),
        "galicia": galicia,
        "perden": sum(1 for v in perdas.values() if v["perda"] > .08),
        "manteñen": sum(1 for v in perdas.values() if v["perda"] <= .02),
        "por_concello": perdas,
        "top_perda": [[k, concellos.get(k, ""), v["perda"], v["pico"], v["hoxe"]]
                      for k, v in ordenados[:10]],
        "top_medra": [[k, concellos.get(k, ""), v["medra"], v["ini"], v["hoxe"]]
                      for k, v in sorted(perdas.items(),
                                         key=lambda kv: -kv[1]["medra"])[:10]],
    })

    # ── 7. Índice de busca ───────────────────────────────────────────────
    busca = [[e["n"], e["ine"], "c" if e["tipo"] == "concello" else "p"]
             for e in idx if e["tipo"] in ("concello", "parroquia")]
    escribir("busca.json", busca)

    # ── 8. As cifras que amosa a interface ───────────────────────────────
    #
    # Estaban escritas a man en `lib/atlas.ts` e no JSX, e xa se desviaran:
    # o contador de A Nosa Xente dicía 14.388 biografías, `cifras.json` dicía
    # 14.316 e no mapa había 5.528, porque só se debuxan as persoas cuxo
    # oficio casa cunha das cinco familias. Tres números para a mesma cousa,
    # e ningún deles calculado.
    #
    # Aquí sae todo do que se acaba de escribir. E distínguese o que se
    # **coñece** do que se **debuxa**, que non é o mesmo e non se pode
    # chamar igual: hai 80.010 pezas de patrimonio no catálogo, 64.397 teñen
    # coordenada (os xacementos gárdanse sen situar) e no mapa vense 14.272,
    # que é unha mostra por tipoloxía porque sesenta e catro mil puntos
    # xuntos non se ven.
    cifras = ler("cifras.json") or {}
    import json as _j
    _fit = _j.loads((RAIZ / "data" / "historia" / "fitos.json")
                    .read_text(encoding="utf-8"))
    anos_fitos = [f["ano"] for p in _fit["periodos"] for f in p["fitos"]] or [0, 0]
    conta = {
        "nota": "Xerado por scripts/atlas-datos.py. Se algunha cifra da "
                "interface non está aquí, é que se escribiu a man.",
        "categorias": {
            "terra": [len(micro), "lugares con nome"],
            # Cóntase o ficheiro, non se escribe. Se algún día se engade
            # unha clase de lugar, o contador enteírase soo.
            "destacados": [len(destacados), "lugares destacados"],
            # Do primeiro fito ao último, contado. Estaba escrito 1001 a
            # man, nun ficheiro cuxa nota di que o que non está aquí é que
            # se escribiu a man: caducaba soo cada 1 de xaneiro e non
            # describía o corpus, que arranca moito antes.
            "historia": [max(anos_fitos) - min(anos_fitos),
                         "anos de historia"],
            "cultura": [int(cifras.get("patrimonio") or len(pat)),
                        "pezas de patrimonio"],
            "gastro": [int(cifras.get("denominacions_orixe") or 0),
                       "denominacións de orixe"],
            "lendas": [len(lendas), "lugares con lenda"],
            "xente": [int(cifras.get("persoas") or 0), "persoas con biografía"],
        },
        "patrimonio": {
            "catalogado": int(cifras.get("patrimonio") or 0),
            "situado": len(pat),
            "debuxado": len(capas["patrimonio"]),
        },
        "persoas": {
            "con_lugar": int(cifras.get("persoas") or 0),
            "debuxadas": len(persoas),
            "nac_min": min((p[5] for p in persoas if p[5]), default=None),
            "nac_max": max((p[5] for p in persoas if p[5]), default=None),
        },
        "capas": {k: len(v) for k, v in sorted(capas.items())},
        "mapas": len(mapas),
        "lonxas": len(capas.get("lonxas", [])),
        # A parroquia é a unidade coa que Galicia se conta a si mesma, e o
        # panel de A Nosa Terra quería dicir cantas hai. Escribírase «3.792»
        # a man, de memoria, que é exactamente contra o que avisa a nota do
        # principio deste ficheiro. Cóntanse.
        # A cifra oficial é a do Decreto 27/2026, contada do seu anexo, e
        # non a de cantas xeometrías temos. As dúas van, porque son dúas
        # cousas: cantas hai e cantas se debuxan.
        "parroquias": ler("nomenclator.json")["parroquias"],
        "parroquias_debuxadas": sum(1 for e in idx if e["tipo"] == "parroquia"),
    }
    escribir("conta.json", conta)

    total = sum(f.stat().st_size for f in SAIDA.glob("*.json")) // 1024
    print(f"  atlas: {len(list(SAIDA.glob('*.json')))} ficheiros · {total:,} kB")
    for f in sorted(SAIDA.glob("*.json"), key=lambda x: -x.stat().st_size):
        print(f"     {f.name:20} {f.stat().st_size // 1024:>6} kB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
