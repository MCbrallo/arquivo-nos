"""
Os nomes de concello que non son o nome oficial, nun só sitio.

Esta táboa estaba escrita dúas veces —en `entidades.py` e en `toponimia.py`,
coas mesmas tres entradas— e ía por unha terceira ao ingerir Nomes e Voces.
Tres copias da mesma lista significan tres versións distintas o día que
alguén engada unha entrada nunha soa.

Hai dous motivos polos que un nome non casa, e non son o mesmo:

**1. A fonte usa unha forma curta.** O IDEG di «Cangas de Morrazo» e todo o
mundo di «Cangas». Non hai nada que corrixir na fonte: hai que aceptar as
dúas formas.

**2. O concello xa non existe.** «Cerdedo» e «Cotobade» fusionáronse en 2016;
«Cesuras» e «Oza dos Ríos» en 2013. Unha ficha de 1936 que di «Cerdedo» é
correcta: o que cambiou é o mapa, non o dato. Cóntase no concello que o
sucedeu, porque é onde alguén iría buscalo hoxe.

Esa distinción gárdase: `MOTIVO` di por que está cada alias, para que dentro
dun ano se saiba se unha entrada segue tendo sentido ou foi un parche.
"""

from __future__ import annotations

import re
import unicodedata

# alias normalizado → código INE do concello actual
ALIAS_CONCELLO: dict[str, str] = {
    # Forma curta de uso común
    "cangas": "36008",              # oficial: Cangas de Morrazo
    "alfoz": "27002",               # oficial: Alfoz do Castrodouro
    "castro caldelas": "32023",     # oficial: O Castro de Caldelas
    "rairiz da veiga": "32067",     # oficial: Rairiz de Veiga
    "san cristovo cea": "32076",    # oficial: San Cristovo de Cea
    "pontes": "15070",              # oficial: As Pontes de García Rodríguez
    # Concellos desaparecidos por fusión
    "cerdedo": "36902",             # fusionado en Cerdedo-Cotobade (2016)
    "cotobade": "36902",            # idem
    "cesuras": "15902",             # fusionado en Oza-Cesuras (2013)
    "oza dos rios": "15902",        # idem
}

MOTIVO: dict[str, str] = {
    "cangas": "forma curta",
    "alfoz": "forma curta",
    "castro caldelas": "forma curta",
    "rairiz da veiga": "forma curta",
    "san cristovo cea": "o arquivo do Museo do Pobo come o «de» do nome oficial",
    "pontes": "forma curta de uso común de As Pontes de García Rodríguez",
    "cerdedo": "fusión 2016 → Cerdedo-Cotobade",
    "cotobade": "fusión 2016 → Cerdedo-Cotobade",
    "cesuras": "fusión 2013 → Oza-Cesuras",
    "oza dos rios": "fusión 2013 → Oza-Cesuras",
}


# Códigos INE que xa non existen → o do concello que os sucedeu.
#
# Isto NON é o mesmo ca ALIAS_CONCELLO e por iso vai aparte: alí arránxanse
# nomes que non casan, e aquí códigos. Wikidata segue dando o código de antes
# da fusión, e como o mapa non o coñece, esas persoas caían nun burato: nin
# aparecían no concello vello nin no novo. Nove persoas, e ninguén se decatara
# porque un dato mal asignado non se ve, parece un dato.
ALIAS_INE: dict[str, str] = {
    "15026": "15902",   # Cesuras → Oza-Cesuras (2013)
    "15063": "15902",   # Oza dos Ríos → Oza-Cesuras (2013)
    "36011": "36902",   # Cerdedo → Cerdedo-Cotobade (2016)
    "36012": "36902",   # Cotobade → Cerdedo-Cotobade (2016)
}
#
# CORRIXIDO o 1 de agosto de 2026, e o erro merece quedar escrito.
#
# A táboa dicía «36012: Cerdedo» e «36014: Cotobade». As dúas liñas estaban
# mal. Cerdedo é o 36011 e Cotobade o 36012, comprobado en Wikidata (Q1631759
# e Q661657, propiedade P772). E o 36014 **non é Cotobade: é Crecente**, un
# concello vivo dos 313, cunha serie censal enteira e 2.019 veciños en 2021.
#
# O resultado é que toda persoa que Wikidata sitúa en Crecente estábase a
# reescribir a Cerdedo-Cotobade. Crecente quedou con cero biografías e
# Cerdedo-Cotobade con oitenta, delas unhas cantas alleas.
#
# É exactamente o erro que este proxecto ten prohibido desde o ADR-0067
# («os códigos INE nunca se supoñen»), cometido dentro da propia táboa que
# existe para arranxar códigos. Por iso hai agora unha comprobación abaixo.


def _comprobar_alias() -> None:
    """Ningún código aliasado pode ser o dun concello que aínda existe.

    Esta comprobación é a que faltaba. Un alias di «este código morreu, usa
    este outro»; se o código de partida segue vivo, o alias non está a
    arranxar nada: está a roubarlle os datos a un concello e dárllelos a
    outro. E non se ve, porque o concello afectado simplemente aparece
    baleiro.
    """
    import json
    from pathlib import Path

    idx = (Path(__file__).resolve().parents[3]
           / "apps" / "web" / "public" / "datos" / "indice.json")
    if not idx.exists():          # nas probas unitarias non hai datos servidos
        return
    vivos = {e["ine"] for e in json.loads(idx.read_text(encoding="utf-8"))
             if e.get("tipo") == "concello"}
    mortos = sorted(k for k in ALIAS_INE if k in vivos)
    if mortos:
        raise ValueError(
            "ALIAS_INE manda a outro sitio códigos de concellos que existen: "
            + ", ".join(mortos)
            + ". Un alias só vale para un código que xa non está entre os 313."
        )
    perdidos = sorted(v for v in set(ALIAS_INE.values()) if v not in vivos)
    if perdidos:
        raise ValueError(
            "ALIAS_INE apunta a códigos que non existen: " + ", ".join(perdidos)
        )


_comprobar_alias()


def ine_vixente(ine: str) -> str:
    """O código que usa o mapa hoxe. Se xa é o vixente, devólvese igual."""
    return ALIAS_INE.get(str(ine or "").strip(), str(ine or "").strip())


def normalizar(t: str) -> str:
    """Sen acentos, sen artigo (vaia diante ou detrás), sen paréntese, en minúsculas.

    É a mesma normalización en todos os conectores: se cada un fixese a súa,
    a táboa de alias funcionaría nuns e noutros non.

    **O artigo ao final non é un capricho.** Os catálogos alfabetizan movendo o
    artigo detrás —«Fonsagrada, A», «Neves, As»— para que ordene pola inicial
    do nome. É a forma que usa o arquivo do Museo do Pobo, e sen isto perdíanse
    113 gravacións, 65 delas da Fonsagrada soa. Non é un erro da fonte: é unha
    convención de ficheiro, e trátase como tal.
    """
    n = unicodedata.normalize("NFKD", str(t or "")).encode("ascii", "ignore").decode()
    n = n.lower().strip()
    n = re.sub(r"\s*\([^)]*\)", "", n)
    n = re.sub(r",\s*(a|o|as|os)\s*$", "", n)     # «Fonsagrada, A»
    n = re.sub(r"^(a|o|as|os)\s+", "", n)         # «A Fonsagrada»
    return " ".join(n.replace("-", " ").split())


def aplicar(mapa: dict[str, str]) -> dict[str, str]:
    """Engade os alias a un mapa nome→INE, sen pisar o que xa haxa.

    Non se sobrescribe nunca un nome oficial: se «Cangas» chegase algún día a
    ser un concello propio, o alias deixaría de aplicarse só.
    """
    for alias, ine in ALIAS_CONCELLO.items():
        mapa.setdefault(alias, ine)
    return mapa


def formas_de_parroquia(nome_indice: str) -> set[str]:
    """As claves de casamento dun nome de parroquia do Nomenclátor.

    As fontes escriben a mesma parroquia de tres maneiras e isto apareceu
    DÚAS veces nunha semana (gastronomía e dossier parroquial), así que vive
    aquí e non repetido en cada script (a lección de ADR-0055):

    - co nome pelado: «Oleiros» por «San Martiño de Oleiros (San Martiño)»;
    - coa advocación diante: «Santa Mariña de Barcala» por
      «Barcala (Santa Mariña)»;
    - con variantes de grafía: «Augasantas» por «Augas Santas»,
      «Santa María da Arzúa» por «de Arzúa».

    Devolve todas as claves normalizadas baixo as que o nome do índice debe
    poder atoparse. A consulta debe normalizar igual: `normalizar` + quitar
    espazos na segunda pasada + «da»→«de».
    """
    saida: set[str] = set()
    nome = (nome_indice or "").split("(")[0].strip()
    advocacion = ""
    if "(" in (nome_indice or ""):
        advocacion = nome_indice.split("(", 1)[1].rstrip(")").strip()
    candidatos = [nome]
    if advocacion:
        candidatos.append(f"{advocacion} de {nome}")
    for c in candidatos:
        n = normalizar(c)
        saida.add(n)
        saida.add(n.replace(" da ", " de "))
        saida.add(_pegado(n))                              # Toxos Outos
        saida.add(_pegado(n.replace(" da ", " de ")))
    return saida


def formas_laxas_de_parroquia(nome_indice: str) -> set[str]:
    """A inversa da advocación, que vai APARTE porque pode roubar.

    O Nomenclátor di «San Martiño de Oleiros» onde as fontes escriben
    «Oleiros» a secas, así que a cola sen advocación tamén é unha clave. Pero
    é unha clave FEBLE: se no mesmo concello existise unha parroquia chamada
    «Oleiros» de seu, a cola non pode pisala. Por iso quen constrúe o mapa de
    casamento rexistra PRIMEIRO todas as formas fortes de todas as parroquias
    e DESPOIS estas, con setdefault. Cando ían xuntas, a cola dunha parroquia
    rexistrada antes bloqueaba o nome directo doutra, e 23 parroquias
    perderon o seu contido en silencio.
    """
    saida: set[str] = set()
    nome = (nome_indice or "").split("(")[0].strip()
    m = re.match(r"^(?:san|santa|santo|santiago|santaia)\b[\w\s]{0,24}?\bd[ae]\s+(.+)$",
                 normalizar(nome))
    if m:
        cola = m.group(1)
        saida.add(cola)
        saida.add(_pegado(cola))
    return saida


def _pegado(n: str) -> str:
    """Sen espazos e sen letras dobradas na costura: «Augas Santas» pegado é
    «augassantas», con dobre ese, e as fontes escriben «Augasantas». Colapsar
    a letra repetida fai casar as dúas SEN tocar a forma con espazos, que
    segue sendo a primeira que se proba."""
    pegado = n.replace(" ", "")
    return re.sub(r"(.)\1+", r"\1", pegado)


def clave_de_busca(nome_fonte: str) -> list[str]:
    """As formas nas que se debe consultar un nome vindo dunha fonte,
    da máis fiel á máis laxa. Consúltanse en orde e gaña a primeira."""
    n = normalizar((nome_fonte or "").split("(")[0])
    return [n, n.replace(" da ", " de "), _pegado(n),
            _pegado(n.replace(" da ", " de "))]
