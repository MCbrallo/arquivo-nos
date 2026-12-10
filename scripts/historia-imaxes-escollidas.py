"""
Unha imaxe para cada feito que non a tiña, escollida a man e comprobada a máquina.

## Por que non abondaba coa busca automática

`historia-propor-imaxes.py` busca na Galipedia o artigo que mellor casa co
título do fito e colle a súa imaxe principal. Funciona cando o fito é unha
cousa que ten artigo, e falla estrepitosamente cando non:

  · «1.254 castros no visor oficial» → unha foto de **Fidel Castro**
  · «As cifras da represión en Galicia» → unha fosa común de **Burgos**
  · «A Lei de normalización lingüística» → un **mapa de 1603**
  · «Galicia estrea televisión pública» → o logo dunha **televisión privada**

Das once propostas que deu na última pasada, unha era boa. O problema non
ten arranxo con máis regras: o buscador non sabe de que fala o fito.

## O que fai isto

A escolla do SUXEITO faise a man, aquí abaixo, un por un: se o feito é o
encoro de Belesar, o suxeito é o encoro de Belesar. Iso é traballo
editorial e non se pode automatizar sen mentir.

O resto faino a máquina, que é o que a máquina fai ben:

  1. busca ese suxeito en Commons e descarta o que non é unha fotografía
     (mapas, escudos, logos, diagramas, SVG)
  2. pídelle a Commons a licenza REAL do ficheiro, non a que supoñamos
  3. rexeita todo o que non sexa libre ou prohiba obra derivada
  4. escribe a proposta en `data/historia/fitos.json`, que é o canal de
     sempre: despois `historia.py` publica e `historia-imaxes.py` volve
     comprobar cada unha

## O que NON leva imaxe, e por que

Hai feitos que son unha cifra e non unha cousa: que desde 1988 morre máis
xente da que nace, ou que xa hai máis xente que fala sempre castelán. Non
existe unha fotografía dun saldo vexetativo. Poñerlle unha aldea baleira
sería ilustrar, non documentar, e este atlas non ilustra. Quedan sen imaxe
e a lista dío.

    python scripts/historia-imaxes-escollidas.py           # propón
    python scripts/historia-imaxes-escollidas.py --listar  # só ver
"""

from __future__ import annotations

import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
FITOS = RAIZ / "data" / "historia" / "fitos.json"

UA = ("ArquivoNos/0.1 (proxecto de memoria territorial de Galicia; "
      "contacto: https://arquivonos.com)")
COMMONS = "https://commons.wikimedia.org/w/api.php"

LIBRES = ("cc0", "cc by", "cc-by", "public domain", "dominio p", "pd-",
          "attribution", "cc sa", "cc-sa", "cc by-sa", "cc-by-sa")
PROHIBIDAS = ("nd", "no derivat", "sen obra derivada", "non-free", "fair use")

# O que non é unha fotografía do que pasou.
RUIN = re.compile(r"\.svg$|\.pdf$|\.djvu$|\.tif$|mapa|map[_ .-]|locator|escudo|coat[_ ]of|"
                  r"flag|bandeira|logo|seal|blas[oó]n|diagram|icon", re.I)

# ── A escolla, feita a man ───────────────────────────────────────────────
#
# (ano, anaco do título, que buscar en Commons, que se ve na foto).
#
# O texto final é o que se le debaixo da imaxe, e ten que dicir o que se ve,
# non o que pasou: se a foto é do castelo de hoxe e o feito é de 1467, o pé
# di que é o castelo de hoxe. Enganar co pé é peor ca non ter foto.
ESCOLLA: list[tuple[int, str, str, str]] = [
    (-4340, "pintura megalítica", "Dolmen de Dombate",
     "O dolmen de Dombate, o megálito galego con pintura conservada mellor "
     "estudado"),
    (-2589, "campaniforme", "Dolmen de Axeitos",
     "O dolmen de Axeitos, un dos sepulcros reutilizados na Idade do Bronce"),
    (-900, "castros non nacen todos", "Castro de Baroña",
     "O castro de Baroña, na súa península de Porto do Son"),
    (-15, "Lucus Augusti", "Muralla romana Lugo",
     "A muralla romana de Lugo, o perímetro da cidade que fundou Augusto"),
    (80, "Vía Nova", "Miliarios en Portela do home",
     "Miliarios da Vía Nova, a estrada romana XVIII"),
    (80, "cohorte enteira acampa", "Aquis Querquennis campamento",
     "O campamento romano de Aquis Querquennis, en Bande"),
    (132, "coelernos", "Museo Arqueolóxico Ourense",
     "O Museo Arqueolóxico de Ourense, que custodia a epigrafía romana da zona"),
    (212, "Gallaecia deixa de ser", "Diocletianus",
     "Diocleciano, na reforma provincial do cal se crea Gallaecia"),
    (411, "suevos reciben Gallaecia", "Suebi Kingdom Gallaecia",
     "Representación do reino suevo de Gallaecia"),
    (448, "Requiario", "Sueben",
     "Representación dos suevos, o pobo do que Requiario foi rei"),
    (456, "Órbigo", "Braga história",
     "Braga, a capital do reino suevo saqueada en 456"),
    (469, "Hidacio", "Chronicon Hydatius",
     "Un códice da crónica de Hidacio"),
    (561, "I Concilio de Braga", "Sé de Braga catedral",
     "A catedral de Braga, sé dos concilios do reino suevo"),
    (572, "II Concilio de Braga", "Martin of Braga",
     "Martiño de Braga, autor do sermón contra as supersticións do rural"),
    (585, "Leovixildo", "Leovigildo",
     "Leovixildo, o rei visigodo que acaba co reino suevo"),
    (834, "privilexio de Afonso II", "Alfonso II de Asturias",
     "Afonso II, o primeiro rei que peregrinou ao sepulcro"),
    (1075, "catedral románica", "Catedral de Santiago de Compostela románico",
     "A catedral románica de Santiago, comezada en 1075"),
    (1117, "revolución comunal", "Diego Xelmírez",
     "Diego Xelmírez, o arcebispo contra o que se levantou o burgo"),
    (1120, "arcebispado", "Catedral de Santiago de Compostela fachada",
     "A sé compostelá, elevada a arcebispado en 1120"),
    (1467, "Ponferrada", "Castelo de Ponferrada",
     "O castelo de Ponferrada, cercado pola Irmandade"),
    (1467, "Melide", "Melide igrexa San Pedro",
     "Melide, onde se constituíu a Xunta Xeral da Irmandade"),
    (1469, "reconstrución dos castelos", "Castelo de Vimianzo",
     "O castelo de Vimianzo, un dos derrubados e reconstruídos"),
    (1480, "Fernando de Acuña", "Castelo de Monterrei",
     "O castelo de Monterrei, unha das fortalezas do reino"),
    (1486, "Zurita", "Jerónimo Zurita",
     "Xerónimo de Zurita, o cronista da frase discutida"),
    (1492, "Voto de Santiago", "Botafumeiro catedral Santiago",
     "A catedral compostelá, que sostiña o tributo do Voto"),
    (1500, "galego cae dos papeis", "Foro galego documento",
     "Un foro galego, o tipo de documento no que se escribía o país"),
    (1526, "Tabera Fonseca", "Alonso III de Fonseca",
     "Afonso de Fonseca, unha das partes do preito"),
    (1749, "Catastro de Ensenada", "Catastro de Ensenada",
     "Un volume do Catastro de Ensenada"),
    (1763, "Real Provisión", "Pazo de Oca",
     "O pazo de Oca, exemplo do outro extremo da relación foral"),
    (1764, "porta postal de América", "Porto da Coruña dársena",
     "O porto da Coruña, cabeceira do correo marítimo a América"),
    (1784, "Real Sociedade Económica", "Facultade de Xeografía e Historia Santiago",
     "A Universidade de Santiago, onde se instalou a Sociedade Económica"),
    (1791, "Sargadelos", "Sargadelos fábrica",
     "A fábrica de Sargadelos, en Cervo"),
    (1853, "gaita gallega", "Xoán Manuel Pintos",
     "Xoán Manuel Pintos, autor de «A gaita gallega»"),
    (1861, "Xogos Florais", "Álbum de la Caridad 1862",
     "O «Álbum de la Caridad», que recolle os Xogos Florais de 1861"),
    # As catro obras que abren o Rexurdimento. Tiñan imaxe e perdérona ao
    # comprobar a licenza real; as portadas orixinais están en Commons e
    # son dominio público, que é o que había que ter buscado desde o
    # principio.
    (1863, "Cantares gallegos", "Cantares Gallegos",
     "A portada de «Cantares gallegos», de 1863"),
    (1880, "Aires d", "Aires da miña terra Curros Enríquez",
     "Unha edición de «Aires d’a miña terra», de Curros Enríquez"),
    (1880, "Follas novas", "Follas novas Rosalía dedicatoria",
     "«Follas novas», de Rosalía de Castro, na edición de 1880"),
    (1886, "Queixumes dos pinos", "Poemario Queixumes dos Pinos",
     "«Queixumes dos pinos», de Eduardo Pondal, 1886"),
    (448, "Requiario, o primeiro rei", "Suebi kingdom",
     "Representación do reino suevo, do que Requiario foi rei"),
    (1879, "sepulcro baixo a lupa", "Catedral de Santiago cripta",
     "A cripta da catedral de Santiago, onde está o sepulcro"),
    (1900, "quen embarcou en Vigo", "Porto de Vigo",
     "O porto de Vigo, de onde saíron os barcos da emigración"),
    (1904, "Alianza Aresana", "Ares A Coruña porto",
     "Ares, onde a Alianza Aresana levantou a súa escola"),
    (1904, "sociedades de instrución", "Escola de emigrantes Galicia",
     "Unha das escolas que levantaron as sociedades de instrución"),
    (1904, "canle de Panamá", "Panama Canal construction 1904",
     "As obras da canle de Panamá"),
    (1905, "Real Academia Galega", "Real Academia Galega Coruña",
     "A sé da Real Academia Galega, na Coruña"),
    (1910, "Vivero y su Comarca", "Viveiro Lugo",
     "Viveiro, onde a sociedade levantou as súas escolas"),
    (1936, "San Simón convertida en colonia", "Illa de San Simón Redondela",
     "A illa de San Simón, campo de concentración desde 1936"),
    (1936, "cifras documentadas da represión", "Memorial vítimas franquismo Galicia",
     "Un memorial ás vítimas da represión en Galicia"),
    (1936, "Fortaleza do Castro", "Monte do Castro Vigo",
     "O monte do Castro, en Vigo, onde estaba a fortaleza"),
    (1942, "resistencia armada", "Maquis guerrilla antifranquista",
     "Guerrilleiros antifranquistas"),
    (1962, "Elviña e Armeá", "Castro de Elviña",
     "O castro de Elviña, na Coruña"),
    (1963, "Belesar", "Encoro de Belesar",
     "O encoro de Belesar, no Miño"),
    (1965, "Castrelo de Miño", "Encoro Castrelo de Miño",
     "O encoro de Castrelo de Miño"),
    (1976, "Urquiola", "Torre de Hércules Coruña",
     "A costa da Coruña, onde encallou o Urquiola"),
    (1981, "Estatuto de Autonomía", "Parlamento de Galicia Pazo do Hórreo",
     "O Parlamento de Galicia, nacido do Estatuto de 1981"),
    (1983, "normalización lingüística", "Xunta de Galicia San Caetano",
     "San Caetano, sé do goberno que aprobou a lei"),
    (1985, "radio e televisión públicas", "CRTVG San Marcos Santiago",
     "A sé da CRTVG, en San Marcos"),
    (1993, "Patrimonio Mundial", "Camiño de Santiago peregrinos",
     "Peregrinos no Camiño de Santiago"),
    (2002, "Parque Nacional", "Illas Cíes",
     "As illas Cíes, no parque nacional"),
    (2006, "vaga de lume de agosto de 2006", "Incendio forestal Galicia",
     "Un incendio forestal en Galicia"),
    (2017, "Outubro de 2017", "Incendio en el Monte Galleiro",
     "O lume do monte Galleiro, en outubro de 2017"),
    (2021, "eucalipto", "Plantación de eucalipto Galicia",
     "Unha plantación de eucalipto en Galicia"),
    (2026, "castros no visor oficial", "Castro de Santa Trega",
     "O castro de Santa Trega, na Guarda"),
]

# Os que quedan sen imaxe a propósito, porque son unha cifra e non unha
# cousa. Escríbese aquí para que se saiba que non é un esquecemento.
SEN_IMAXE_A_PROPOSITO = {
    (1988, "morrendo máis xente da que nace"),
    (2023, "fala sempre en castelán"),
    # Estes tres non son unha cifra: é que non hai en Commons unha imaxe
    # libre que sexa DO feito. Buscouse e non a hai, e poñer unha foto
    # doutro sitio ou doutro país sería peor ca deixalo baleiro.
    (1907, "a lei que recoñeceu o dereito a emigrar"),
    (1936, "o golpe militar en Galicia"),
    (1941, "a orde de ocupar as escolas dos americanos"),
}


def pedir(params: dict) -> dict:
    q = urllib.parse.urlencode(params)
    r = urllib.request.Request(f"{COMMONS}?{q}", headers={"User-Agent": UA})
    with urllib.request.urlopen(r, timeout=60) as a:
        return json.loads(a.read())


def buscar(termo: str) -> list[str]:
    d = pedir({"action": "query", "list": "search", "srsearch": termo,
               "srnamespace": "6", "srlimit": "14", "format": "json"})
    return [m["title"] for m in d.get("query", {}).get("search", [])]


def ficha(titulo: str) -> dict | None:
    d = pedir({"action": "query", "titles": titulo, "prop": "imageinfo",
               "iiprop": "extmetadata|url|size", "format": "json"})
    for p in (d.get("query", {}).get("pages") or {}).values():
        ii = (p.get("imageinfo") or [{}])[0]
        if ii:
            return ii
    return None


def libre(lic: str) -> bool:
    b = lic.lower()
    if any(x in b for x in PROHIBIDAS):
        return False
    return any(x in b for x in LIBRES)


def limpar(html: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html or "")).strip()


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    so_listar = "--listar" in sys.argv
    forzar = "--forzar" in sys.argv
    doc = json.loads(FITOS.read_text(encoding="utf-8"))
    fitos = [f for p in doc["periodos"] for f in p["fitos"]]

    postas, sen, xa = 0, [], 0
    for ano, anaco, consulta, pe in ESCOLLA:
        alvo = next((f for f in fitos
                     if f.get("ano") == ano and anaco.lower() in f["titulo"].lower()),
                    None)
        if alvo is None:
            sen.append(f"{ano} «{anaco}»: non hai ese fito no corpus")
            continue
        # ## Cando xa hai imaxe pero non se pode ensinar
        #
        # Catro fitos do Rexurdimento traían a portada dixitalizada por
        # Galiciana, que é a fonte boa e é dominio público. O problema é
        # que a canle que serve as imaxes só sabe construír o URL de
        # Commons, así que esas catro quedaban no dato e non se vían.
        #
        # Con `--forzar` engádese unha imaxe de Commons DIANTE e a de
        # Galiciana queda detrás: non se perde a procedencia, e a que se
        # ensina é a que se pode ensinar.
        ten = alvo.get("imaxes") or []
        de_commons = any("commons.wikimedia.org" in (i.get("pagina") or "")
                         for i in ten)
        if ten and (de_commons or not forzar):
            xa += 1
            continue
        try:
            candidatos = [t for t in buscar(consulta) if not RUIN.search(t)]
        except Exception as e:                               # noqa: BLE001
            sen.append(f"{ano} {anaco}: {type(e).__name__} ao buscar")
            continue
        escollido = None
        for t in candidatos[:5]:
            try:
                ii = ficha(t)
            except Exception:                                # noqa: BLE001
                continue
            if not ii:
                continue
            meta = ii.get("extmetadata") or {}
            lic = limpar((meta.get("LicenseShortName") or {}).get("value", ""))
            if not libre(lic):
                continue
            if (ii.get("width") or 0) < 500:
                continue
            escollido = {
                "titulo": t,
                "licenza": lic,
                "autor": limpar((meta.get("Artist") or {}).get("value", ""))[:120],
            }
            break
        if not escollido:
            sen.append(f"{ano} {anaco}: nada libre en «{consulta}»")
            continue
        nome = escollido["titulo"][5:].replace(" ", "_")
        alvo["imaxes"] = [{
            "descricion": pe,
            # `safe=":"` non é un detalle: sen el o dous puntos de «File:»
            # sae como «File%3A», e despois nada sabe partir ese URL para
            # sacar o nome do ficheiro. A folla de contactos veu enteira en
            # vermello por isto.
            "pagina": "https://commons.wikimedia.org/wiki/"
                      + urllib.parse.quote(escollido["titulo"].replace(" ", "_"),
                                           safe=":"),
            "licenza": escollido["licenza"],
            "custodia": "Wikimedia Commons"
                        + (f", autor {escollido['autor']}" if escollido["autor"] else ""),
            "autor": escollido["autor"],
            "proposta": f"escolla a man do suxeito «{consulta}», "
                        f"licenza comprobada en Commons",
        }] + list(ten)
        postas += 1
        print(f"  ✓ {ano:>6} {alvo['titulo'][:46]:46} → {nome[:44]} "
              f"· {escollido['licenza']}")
        time.sleep(0.2)

    print(f"\n  {postas} imaxes novas · {xa} xa tiñan · {len(sen)} sen atopar")
    for s in sen:
        print(f"      · {s}")
    if not so_listar and postas:
        FITOS.write_text(json.dumps(doc, ensure_ascii=False, indent=1),
                         encoding="utf-8")
        print(f"\n  escrito en {FITOS.relative_to(RAIZ)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
