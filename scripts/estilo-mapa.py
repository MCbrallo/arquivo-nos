"""
O mapa deixa de ter cores de librería e pasa a ser unha lámina en grises.

O estilo tiña 55 capas coas cores escritas a man e sacadas de calquera
sitio: `#e6f0e4` para os parques, `#cde5f6` para a auga, `#f7fafc` de fondo.
É a paleta pastel que trae calquera estilo de exemplo, e faino parecer o que
é, unha saída de sistema de información xeográfica sen deseñar.

## O criterio, e non é meu

**Un basemap non compite co dato: sostense debaixo del.** O que hoxe fai
todo o mundo que fai isto ben é un fondo monocromo e a cor reservada para o
que se quere contar. Aquí iso encaixa ademais coa casa: temos nove capas de
datos que xa teñen a súa cor comprobada a ΔE, e o fondo estáballes a roubar
atención con verdes e azuis que non significan nada.

## De onde sae o gris

Da mesma medida que a paleta da interface: as tres fotografías do voo
americano de 1956, onde `a* = 0,00` e `b* = 0,00` nas quince mostras. **O
país fotografado en 1956 é neutro**, así que o mapa é neutro.

Agora ben, e isto dise porque importa: **o voo non dá tons claros**. A
escala medida vai de L* 33 a L* 78, e unha lámina precisa un papel arredor
de L* 96. Así que aquí **o ton está medido e a claridade está decidida**: a
cor é a que dixo a fotografía, que é ningunha, e os chanzos escóllense pola
lexibilidade e compróbanse por contraste, non a ollo.

Un mapa que finxa ter medido o que non mediu sería o mesmo erro que unha
cifra sen fonte.

## O que se retira ademais das cores

**O halo da costa.** Dúas liñas azuis de 24 e 8 píxeles con desenfoque de 26
e 10 arredor de Galicia. Era o elemento que máis chamaba a atención da
pantalla e non dicía absolutamente nada: só facía que a beira do país
parecese desenfocada.

Escribe `apps/web/public/datos/atlas/estilo.json`.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

from rutas import Datos  # noqa: E402

WEB = Datos()

# A escala. Ton neutro medido, claridade decidida e comprobada.
#
#   papel     a terra, e o que máis superficie ocupa
#   auga      máis escura ca a terra: nunha lámina impresa o mar leva trama
#   veo       o que hai fóra de Galicia, que existe e non manda
#   fío       as liñas finas: rúas, camiños
#   trazo     as liñas que si contan: estradas principais, ríos
#   marca     os lindes
#   tinta     as etiquetas
# O mar tiña que verse, e non se vía.
#
# `auga` estaba a #e3e5e5 e o `papel` a #f4f4f3: dezasete puntos de luz de
# diferenza sobre douscentos cincuenta e cinco. O Atlántico, as rías e a
# ría de Vigo debuxábanse todas e non se distinguía ningunha, así que
# Galicia parecía flotar nun folio. Un país cuxa metade da historia é o mar
# non pode ter o mar invisible.
#
# E `veo`, o que hai fóra, estaba aínda máis preto do papel, así que España
# e Portugal tampouco existían.
G = {
    "papel": "#f4f4f3",
    "auga": "#ccd6d8",
    "veo": "#dfe2e1",
    "fio": "#dcdcdb",
    "trazo": "#c4c4c3",
    "marca": "#b0b0af",
    "tinta": "#3a3a39",
    "tinta_feble": "#6e6e6d",
    "halo": "#f4f4f3",
}

# Que cor lle toca a cada clase de capa. Vaise polo nome do id, que é como
# están nomeadas as capas do esquema de OpenMapTiles.
POR_NOME = [
    (("background",), G["veo"]),
    (("water", "waterway", "ocean"), G["auga"]),
    (("park", "wood", "grass", "landcover", "landuse", "ice", "glacier",
      "sand", "cemetery", "hospital", "school", "pitch"), G["papel"]),
    (("building",), G["fio"]),
    (("motorway", "trunk", "primary", "highway_major"), G["trazo"]),
    (("secondary", "tertiary", "minor", "path", "rail", "bridge", "tunnel",
      "aeroway", "transit", "ferry", "pier"), G["fio"]),
    (("boundary", "admin"), G["marca"]),
]


# ── A que zoom empeza a ter sentido cada cousa ───────────────────────────
#
# Vendo Galicia enteira, as autovías cruzan o país de punta a punta e son o
# trazo máis longo e continuo da pantalla. Sobre un mapa de puntos (as
# catorce mil biografías, os catorce mil bens) lense como se fosen datos:
# alguén preguntou que rutas eran esas que atravesaban a xente.
#
# Non son rutas: é a rede viaria do mapa base, e a esa escala non responde
# ningunha pregunta. Unha autovía significa algo cando xa se ve por onde
# pasa; a nove de zoom só significa que hai unha liña.
#
# Así que cada clase de liña ten un zoom a partir do cal se debuxa, e antes
# non existe. Non se esvaece: non se pide.
DENDE = [
    (("motorway", "trunk", "highway_major"), 8.5),
    (("primary",), 9.5),
    (("secondary",), 10.5),
    (("tertiary",), 11.5),
    (("minor", "service", "track"), 12.5),
    (("path", "pedestrian", "footway"), 13.5),
    (("rail", "transit"), 9.5),
    (("building",), 14),
    (("ferry",), 8),
    # A auga e os lindes non levan chan: son o debuxo do país.
]


def dende_de(idc: str) -> float | None:
    i = idc.lower()
    for nomes, z in DENDE:
        if any(n in i for n in nomes):
            return z
    return None


def cor_de(idc: str) -> str | None:
    i = idc.lower()
    for nomes, cor in POR_NOME:
        if any(n in i for n in nomes):
            return cor
    return None


# ── As tres láminas ──────────────────────────────────────────────────────
#
# Un modo que non chega ao mapa non é un modo: é un panel escuro sobre un
# mapa claro, e o texto do panel queda ilexible porque a metade do que hai
# detrás é branco. Probeino e non se lía nada.
#
# Así que a mesma repartición de papeis (terra, auga, veo, fío, trazo,
# marca, tinta) faise tres veces, unha por modo, coas cores dos tokens do
# handoff. E escríbese que capa leva que papel, para que a aplicación poida
# repintar sen ter que saber nada do esquema de OpenMapTiles.
LAMINAS = {
    # A clara é a que xa había: medida do voo de 1956, croma cero.
    "claro": dict(G),
    "escuro": {
        "papel": "#1a2127", "auga": "#080f13", "veo": "#101519",
        "fio": "#232b32", "trazo": "#2f3941", "marca": "#3d4952",
        "tinta": "#c8d0d4", "tinta_feble": "#8b959e", "halo": "#0f151a",
    },
    "arquivo": {
        "papel": "#e0d8c3", "auga": "#cfc4a8", "veo": "#d9d0b8",
        "fio": "#d5cbb2", "trazo": "#c3b696", "marca": "#b0a181",
        "tinta": "#3a3020", "tinta_feble": "#6a5d45", "halo": "#e8e1cf",
    },
}


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    ruta = WEB / "atlas" / "estilo.json"
    if not ruta.exists():
        print("  x non hai estilo.json")
        return 1
    d = json.loads(ruta.read_text(encoding="utf-8"))

    tocadas = sen_tocar = subidas = 0
    for capa in d["layers"]:
        idc = capa["id"]
        p = capa.setdefault("paint", {})
        t = capa["type"]

        if t == "symbol":
            # As etiquetas: tinta escura e halo do propio papel, para que se
            # lean sen a mancha branca que deixaba o halo de antes.
            if "text-color" in p:
                p["text-color"] = (G["tinta"] if any(
                    k in idc for k in ("city", "town", "state", "country"))
                    else G["tinta_feble"])
            if "text-halo-color" in p:
                p["text-halo-color"] = G["halo"]
                p["text-halo-width"] = 1.6
                p["text-halo-blur"] = 0
            tocadas += 1
            continue

        # O chan de zoom, antes da cor: unha capa que non se pide non se
        # pinta, e así o mapa a escala de país queda co que é o país.
        z = dende_de(idc)
        if z is not None and capa.get("minzoom", 0) < z:
            capa["minzoom"] = z
            subidas += 1

        cor = cor_de(idc)
        if cor is None:
            sen_tocar += 1
            continue
        if t == "background":
            p["background-color"] = cor
        elif t == "fill":
            p["fill-color"] = cor
            p.pop("fill-outline-color", None)
        elif t == "line":
            p["line-color"] = cor
        tocadas += 1

    # A tipografía das etiquetas NON se toca.
    #
    # Aquí houbo un bloque que poñía Noto Sans Bold e letter-spacing ás
    # etiquetas grandes, e foi o que fixo que se cortasen na pantalla: o
    # espazado ensancha o texto pero MapLibre calcula a caixa de colisión
    # antes, así que «Santiago de Compostela» quedaba medio comido polas
    # súas propias marxes. O peso e o espazado do estilo orixinal están
    # afinados polo esquema, e un retoque cego por riba estraga máis do que
    # arranxa.

    ruta.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")),
                    encoding="utf-8")

    # ── O ficheiro dos modos FOI ─────────────────────────────────────────
    #
    # Aquí escribíase `estilo-modos.json`: que papel leva cada capa, para
    # repintar o mapa en quente ao cambiar entre claro, escuro e arquivo.
    # Retiráronse os modos escuro e arquivo, así que ninguén volveu ler
    # ese ficheiro, e un ficheiro servido que ninguén le é exactamente o
    # que as portas de órfãos e atribucións existen para cazar. Se os
    # modos volven, isto recupérase do historial.
    modos_vello = WEB / "atlas" / "estilo-modos.json"
    if modos_vello.exists():
        modos_vello.unlink()
        print("  estilo-modos.json retirado: sen modos non hai repintado")
    # Este número non é informativo: é unha acusación.
    #
    # Levaba tres execucións dicindo «3 sen regra e sen tocar», e as tres eran
    # `highway_major_casing`, `_inner` e `_subtle`: as autoestradas, que en
    # OpenMapTiles non se chaman «motorway» senón «highway_major», así que as
    # regras non casaban con elas.
    #
    # No modo claro ninguén o viu, porque quedaban en #e5ebf0 sobre un papel
    # #f4f4f3 e non se distinguen. O día que o mapa se puxo escuro
    # apareceron: tres liñas brancas e grosas cruzando Galicia de punta a
    # punta. Un reconto que ninguén le é un reconto que non existe.
    if sen_tocar:
        print(f"  ATENCIÓN: {sen_tocar} capas sen regra. Miralas.")
    print(f"  {tocadas} capas recoloreadas · {sen_tocar} sen regra e sen tocar")
    print(f"  {subidas} capas coa súa altura mínima: a rede viaria non se "
          f"debuxa ata que significa algo")
    print(f"  escala: papel {G['papel']} · auga {G['auga']} · "
          f"trazo {G['trazo']} · tinta {G['tinta']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
