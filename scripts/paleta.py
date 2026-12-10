"""
A paleta non se escolle: mídese, e sae do propio arquivo.

Este proxecto ten unha norma dura, e é a razón de que se poida crer: **os
códigos INE compróbanse contra a xeometría, non se escriben de memoria**
(ADR-0067). E ten a maquinaria para a cor: distancia CIEDE2000 e simulación
de dicromacia, que xa vixían que dúas categorías do mapa non se confundan.

Faltaba aplicar a norma á cor da propia interface, que estaba escrita a man
coma en calquera outra páxina do mundo.

## O primeiro que dixo a medida foi que o plan estaba equivocado

O plan de agosto dicía que o sepia sairía do voo americano de 1956. Ao
medilo: **`a* = 0.0` e `b* = 0.0` nas quince mostras, das tres zonas.** O
IGN serve esa serie en gris puro. Non hai sepia que extraer, porque non o
hai na fotografía. Escribírase de memoria, que é como se escriben as cores.

Así que se mide o que si está:

- **A escala de grises do país fotografado en 1956.** De L* 33 no Courel a
  L* 78 na Terra Chá. Esa é a escala de superficies: non é unha cor
  inventada, é a que tiña Galicia na única fotografía completa que se lle
  fixo antes de que cambiase todo.
- **O acento, das fotografías que a propia páxina xa amosa.** Non doutro
  sitio: das mesmas imaxes que hoxe están na portada e nas categorías.

## E a porta tampouco era a que eu pensaba

O primeiro intento pasoulle aos fondos a porta de ΔE 2000 >= 12 e
rexeitounos case todos. **Con razón, e por unha razón que era miña:** esa
porta existe para que dúas CATEGORÍAS DUN MAPA non se confundan, e un fondo
non é unha categoría. Unha escala de grises **ten** que ter os chanzos
preto uns dos outros; se cada dous fondos se distinguisen coma dúas cores
dunha lenda, non sería unha escala, sería un arlequín.

O que se lle esixe a unha escala de superficies é outra cousa:

1. **Que suba sempre**, cun paso mínimo de luminosidade, para que ao apilar
   dúas superficies se vexa o bordo.
2. **Que o texto se lea enriba de todas**, que é a regra de verdade e a que
   mide a WCAG: 4,5 a 1 para texto normal.

O acento si pasa a porta de ΔE, porque o acento si é unha categoría.

## Unha soa fórmula

A distancia **non se escribe aquí**. Vive en `apps/web/scripts/cor.mjs`, e
chámase por `paleta-porta.mjs`. Dúas copias da mesma conta acaban sendo
dúas contas distintas, e a que falla é a que ninguén mira.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

BRONCE = RAIZ / "data" / "bronze" / "paleta"
SAIDA = RAIZ / "packages" / "core" / "paleta-medida.css"
PORTA = RAIZ / "apps" / "web"

UA = ("ArquivoNos/0.1 (proxecto de memoria territorial de Galicia; "
      "contacto: https://arquivonos.com)")

# Teselas do voo americano en tres sitios distintos, para non medir a cor
# dun so revelado. A Terra Cha e chaira agricola, o Courel e monte e rocha,
# a ria de Arousa ten auga e area. Coordenadas en EPSG:3857.
MOSTRAS = [
    {"id": "voo56-terra-cha", "que": "Voo americano 1956, Terra Chá",
     "bbox": "-836000,5395000,-830000,5401000"},
    {"id": "voo56-courel", "que": "Voo americano 1956, O Courel",
     "bbox": "-780000,5320000,-774000,5326000"},
    {"id": "voo56-arousa", "que": "Voo americano 1956, ría de Arousa",
     "bbox": "-950000,5285000,-944000,5291000"},
]

WMS = ("https://www.ign.es/wms/pnoa-historico?service=WMS&version=1.1.1"
       "&request=GetMap&layers=AMS_1956-1957&styles=&format=image/jpeg"
       "&srs=EPSG:3857&width=512&height=512&bbox={bbox}")

ATRIBUCION = "Voo americano 1956 e 1957 (serie B) · Instituto Geográfico Nacional"

# As fotografias que a propia paxina xa amosa. O acento non pode sair do voo
# de 1956 porque ali non hai cor ningunha.
FOTOS = [
    {"f": "portada.jpg", "que": "Portada de Arquivo Nós"},
    {"f": "lendas.jpg", "que": "Imaxe da categoría Lendas"},
    {"f": "gastronomia.jpg", "que": "Imaxe da categoría Gastronomía"},
]

# Paso minimo de luminosidade entre dous fondos seguidos: por baixo disto
# duas superficies apiladas non teñen bordo visible.
PASO_L = 6.0
# WCAG 2.1 para texto normal.
CONTRASTE = 4.5
# Por baixo deste croma unha cor e gris e non serve de acento.
CROMA_MINIMO = 18.0

# As duas tintas, e por que hai duas.
#
# A primeira medida dixo que catro dos seis grises do voo non chegan a
# 4,5:1 coa tinta escura. E certo, e non e un fallo da medida: e que a
# escala vai de L* 33 a L* 78, e **ningunha escala que atravese o medio
# pode levar a mesma tinta en todo o percorrido**. Un fondo de L* 33 leva
# letra clara; un de L* 78 leva letra escura. Iso non e unha excepcion:
# e como funciona calquera sistema de deseno serio.
#
# Asi que non se descartan os grises escuros: **mídese onde cambia a
# tinta**, e o punto de cambio sae da WCAG e non do ollo.
TINTA_ESCURA = (26, 42, 55)
TINTA_CLARA = (245, 248, 250)


# -- Cor -----------------------------------------------------------------
#
# So o que fai falta para agrupar e para medir contraste. A distancia
# CIEDE2000 non esta aqui a proposito: esta en `cor.mjs`.

def _srgb_lineal(c: float) -> float:
    c /= 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def rgb_a_lab(r: int, g: int, b: int) -> tuple[float, float, float]:
    rl, gl, bl = _srgb_lineal(r), _srgb_lineal(g), _srgb_lineal(b)
    x = (0.4124 * rl + 0.3576 * gl + 0.1805 * bl) / 0.95047
    y = (0.2126 * rl + 0.7152 * gl + 0.0722 * bl)
    z = (0.0193 * rl + 0.1192 * gl + 0.9505 * bl) / 1.08883

    def f(t: float) -> float:
        return t ** (1 / 3) if t > 0.008856 else (7.787 * t + 16 / 116)

    fx, fy, fz = f(x), f(y), f(z)
    return (116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz))


def croma(rgb: tuple[int, int, int]) -> float:
    _, a, b = rgb_a_lab(*rgb)
    return abs(a) + abs(b)


def luminancia(r: int, g: int, b: int) -> float:
    rl, gl, bl = _srgb_lineal(r), _srgb_lineal(g), _srgb_lineal(b)
    return 0.2126 * rl + 0.7152 * gl + 0.0722 * bl


def contraste(a: tuple[int, int, int], b: tuple[int, int, int]) -> float:
    """A razon de contraste da WCAG. Non e delta E: mide se un texto se le."""
    la, lb = luminancia(*a), luminancia(*b)
    if la < lb:
        la, lb = lb, la
    return (la + 0.05) / (lb + 0.05)


def _hex(r: int, g: int, b: int) -> str:
    return f"#{r:02x}{g:02x}{b:02x}"


def kmedias_lab(pixeis, k: int, voltas: int = 24):
    """K medias en Lab, con sementes deterministas.

    Nada de aleatoriedade: duas construcions coa mesma imaxe teñen que dar
    a mesma paleta, senon non e unha medida, e unha ocorrencia.
    """
    labs = [rgb_a_lab(*p) for p in pixeis]
    # Sementes repartidas pola luminosidade, que e o eixo que mais separa
    # unha fotografia aerea en branco e negro.
    orde = sorted(range(len(labs)), key=lambda i: labs[i][0])
    centros = [labs[orde[int((i + 0.5) * len(orde) / k)]] for i in range(k)]
    grupos: list[list[int]] = [[] for _ in range(k)]
    for _ in range(voltas):
        grupos = [[] for _ in range(k)]
        for i, la in enumerate(labs):
            j = min(range(k), key=lambda c: sum(
                (la[d] - centros[c][d]) ** 2 for d in range(3)))
            grupos[j].append(i)
        novos = []
        for j in range(k):
            if not grupos[j]:
                novos.append(centros[j])
                continue
            novos.append(tuple(
                sum(labs[i][d] for i in grupos[j]) / len(grupos[j])
                for d in range(3)))
        if novos == centros:
            break
        centros = novos
    # Devolvese o pixel real mais proximo a cada centro, non a media: unha
    # media en Lab pode caer fora do sRGB e daria unha cor que non existe na
    # imaxe, que e xusto o que non queremos.
    saida = []
    for j in range(k):
        if not grupos[j]:
            continue
        i = min(grupos[j], key=lambda i: sum(
            (labs[i][d] - centros[j][d]) ** 2 for d in range(3)))
        saida.append(pixeis[i])
    return saida


def _mostraxe(im, k):
    """As cores dominantes dunha imaxe, sen o bordo.

    Recortase o dez por cento de cada lado: os WMS adoitan devolver marxe
    branca e as fotografias adoitan levar viñeteado, e as duas cousas
    inventarian un extremo da escala que non esta na imaxe.
    """
    w, h = im.size
    im = im.crop((w // 10, h // 10, w * 9 // 10, h * 9 // 10)).resize((90, 90))
    return kmedias_lab(list(im.convert("RGB").getdata()), k)


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        import httpx
        from PIL import Image
    except ImportError as e:
        print(f"  x falta {e.name}")
        return 1
    BRONCE.mkdir(parents=True, exist_ok=True)

    # -- 1. A escala: os grises reais de Galicia en 1956 ------------------
    grises: list[dict] = []
    with httpx.Client(timeout=90.0, headers={"User-Agent": UA}) as c:
        for m in MOSTRAS:
            ruta = BRONCE / f"{m['id']}.jpg"
            if not ruta.exists():
                r = c.get(WMS.format(bbox=m["bbox"]))
                if r.status_code != 200 or r.content[:2] != b"\xff\xd8":
                    print(f"  x {m['id']}: o WMS non deu unha imaxe "
                          f"({r.status_code}, {len(r.content)} bytes)")
                    return 1
                ruta.write_bytes(r.content)
            for cor in _mostraxe(Image.open(ruta), 5):
                grises.append({"rgb": cor, "de": m["que"], "id": m["id"],
                               "L": rgb_a_lab(*cor)[0]})

    croma_voo = max(croma(g["rgb"]) for g in grises)

    # Unha escala subindo, esixindo o paso minimo. Non se colle a mais
    # bonita: collese a que cumpre, empezando pola mais escura.
    grises.sort(key=lambda g: g["L"])
    escala: list[dict] = []
    for g in grises:
        if not escala or g["L"] - escala[-1]["L"] >= PASO_L:
            escala.append(g)

    # -- 2. O acento: as fotografias que a paxina xa amosa ----------------
    acentos: list[dict] = []
    for fo in FOTOS:
        ruta = RAIZ / "apps" / "web" / "public" / "atlas" / fo["f"]
        if not ruta.exists():
            continue
        for cor in _mostraxe(Image.open(ruta), 6):
            if croma(cor) < CROMA_MINIMO:
                continue          # un acento gris non e un acento
            acentos.append({"rgb": cor, "de": fo["que"], "id": fo["f"],
                            "L": rgb_a_lab(*cor)[0]})

    # A porta de delta E, que aqui si corresponde: un acento e unha categoria.
    acentos.sort(key=lambda x: -croma(x["rgb"]))
    por_hex: dict[str, dict] = {}
    for a in acentos:
        por_hex.setdefault(_hex(*a["rgb"]), a)
    veredicto: dict = {"pasan": [], "chocan": []}
    if por_hex:
        pr = subprocess.run(
            ["node", "scripts/paleta-porta.mjs"],
            cwd=PORTA, input=json.dumps({"cores": list(por_hex)}),
            capture_output=True, text=True, encoding="utf-8", errors="replace")
        if pr.returncode:
            print(f"  x a porta de cor fallou: {(pr.stderr or '')[:300]}")
            return 1
        veredicto = json.loads(pr.stdout)
    escollidos = [por_hex[h] for h in veredicto["pasan"]][:3]

    # -- 3. A porta que de verdade importa: que o texto se lea ------------
    #
    # Cada superficie leva a tinta que se le nela. Se ningunha das duas
    # chega, esa superficie non serve para levar texto e dise.
    for g in escala:
        cesc = contraste(TINTA_ESCURA, g["rgb"])
        ccla = contraste(TINTA_CLARA, g["rgb"])
        g["tinta"] = "escura" if cesc >= ccla else "clara"
        g["contraste"] = max(cesc, ccla)
    #
    # E os medios non admiten ningunha das duas. Tampouco iso e un fallo:
    # **sobre un gris do cincuenta por cento non se le nada**, nin escuro
    # nin claro, e ningunha paleta do mundo o arranxa. O que si se pode
    # facer, e o que fai un sistema serio, e **dicilo**: eses chanzos
    # existen e serven, para enchidos do mapa, bordos e bandas de figura,
    # pero teñen prohibido levar texto.
    for g in escala:
        g["admite_texto"] = g["contraste"] >= CONTRASTE
    con_texto = [g for g in escala if g["admite_texto"]]
    sen_texto = [g for g in escala if not g["admite_texto"]]
    # Onde cambia a tinta: o primeiro chanzo, de abaixo a arriba, que xa
    # admite letra escura. Non e unha decision, e onde a WCAG a pon.
    cambio = next((g["L"] for g in escala
                   if g["tinta"] == "escura" and g["admite_texto"]), None)

    papeis = ["lousa", "granito", "brisa", "papel", "cal", "luz"]
    liñas = [
        "/* MEDIDO, NON ESCOLLIDO. Xerado por `scripts/paleta.py`.",
        " *",
        " * A escala de superficies son pixeles reais do voo americano de",
        " * 1956 e 1957 en tres zonas de Galicia, agrupados en Lab con k",
        f" * medias. Esixenselle paso de L* >= {PASO_L:.0f} entre dous seguidos e",
        f" * contraste >= {CONTRASTE} a 1 coa tinta que corresponda, que e a regra",
        " * da WCAG. Cada superficie di cal e a sua tinta: unha escala que",
        " * atravesa o medio non pode levar a mesma en todo o percorrido.",
        " *",
        " * NON se lles pasa a porta de delta E das categorias do mapa: unha",
        " * escala ten que ter os chanzos preto, senon non e unha escala.",
        " * Os acentos si a pasan, porque un acento si e unha categoria, e",
        " * saen das fotografias que a propia paxina amosa.",
        " *",
        f" * {ATRIBUCION}",
        " */",
        ":root {",
    ]
    rexistro: list[dict] = []
    for i, g in enumerate(escala[:len(papeis)]):
        h, nome = _hex(*g["rgb"]), papeis[i]
        if g["admite_texto"]:
            liñas.append(f"  /* {g['de']} · L* {g['L']:.0f} · "
                         f"tinta {g['tinta']} a {g['contraste']:.1f}:1 */")
            liñas.append(f"  --gal-medido-{nome}: {h};")
            liñas.append(f"  --gal-tinta-sobre-{nome}: "
                         f"{_hex(*(TINTA_ESCURA if g['tinta'] == 'escura' else TINTA_CLARA))};")
        else:
            liñas.append(f"  /* {g['de']} · L* {g['L']:.0f} · SEN TEXTO: "
                         f"o mellor que da e {g['contraste']:.1f}:1. Vale para")
            liñas.append("     enchidos, bordos e bandas de figura, non para letra. */")
            liñas.append(f"  --gal-medido-{nome}-sen-texto: {h};")
        rexistro.append({"papel": "superficie", "nome": nome, "hex": h,
                         "de": g["de"], "L": round(g["L"], 1),
                         "tinta": g["tinta"] if g["admite_texto"] else None,
                         "admite_texto": g["admite_texto"],
                         "contraste": round(g["contraste"], 2)})
    for i, a in enumerate(escollidos):
        h = _hex(*a["rgb"])
        liñas.append(f"  /* {a['de']} · L* {a['L']:.0f} · "
                     f"croma {croma(a['rgb']):.0f} */")
        liñas.append(f"  --gal-medido-acento-{i + 1}: {h};")
        rexistro.append({"papel": "acento", "nome": f"acento-{i + 1}", "hex": h,
                         "de": a["de"], "L": round(a["L"], 1),
                         "croma": round(croma(a["rgb"]), 1)})
    liñas.append("}")
    SAIDA.write_text("\n".join(liñas) + "\n", encoding="utf-8")
    (BRONCE / "medida.json").write_text(
        json.dumps({"atribucion": ATRIBUCION,
                    "porta_acentos": "apps/web/scripts/cor.mjs",
                    "paso_L": PASO_L, "contraste_minimo": CONTRASTE,
                    "croma_maximo_do_voo": round(croma_voo, 2),
                    "cambio_de_tinta_L": round(cambio, 1) if cambio else None,
                    "chanzos_sen_texto": len(sen_texto),
                    "cores": rexistro}, ensure_ascii=False, indent=2),
        encoding="utf-8")

    print(f"  {len(grises)} mostras do voo de 1956 en tres zonas de Galicia")
    print(f"  croma maximo medido: {croma_voo:.2f}  "
          f"(cero e gris puro: non hai sepia que extraer)")
    print(f"\n  escala de superficies, {len(escala[:len(papeis)])} chanzos:")
    for x in [r for r in rexistro if r["papel"] == "superficie"]:
        marca = (f"tinta {x['tinta']:<7} {x['contraste']}:1" if x["admite_texto"]
                 else f"SEN TEXTO   {x['contraste']}:1")
        print(f"      {x['hex']}  {x['nome']:<8} L* {x['L']:>5}  {marca}   {x['de']}")
    print(f"\n  acentos das fotografias propias, {len(escollidos)} de "
          f"{len(por_hex)} candidatos:")
    for x in [r for r in rexistro if r["papel"] == "acento"]:
        print(f"      {x['hex']}  {x['nome']:<8} L* {x['L']:>5}  "
              f"croma {x['croma']:>5}   {x['de']}")
    if veredicto["chocan"]:
        print(f"\n  {len(veredicto['chocan'])} acentos rexeitados por "
              f"confundirse con outro:")
        for c in veredicto["chocan"][:5]:
            print(f"      {c['a']} con {c['b']} en {c['vision']} "
                  f"(delta E {c['de']})")

    if sen_texto:
        print(f"\n  {len(sen_texto)} chanzos medios non admiten texto con "
              f"ningunha das duas tintas, e quedan marcados como tales:")
        for g in sen_texto:
            print(f"      {_hex(*g['rgb'])}  o mellor que da e "
                  f"{g['contraste']:.1f}:1")
    if len(con_texto) < 3:
        print(f"\n  x so {len(con_texto)} chanzos admiten texto: "
              f"non chega para un sistema")
        return 1
    print(f"\n  ok escrito {SAIDA.relative_to(RAIZ)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
