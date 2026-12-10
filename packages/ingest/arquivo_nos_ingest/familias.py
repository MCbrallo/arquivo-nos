"""
As cinco familias de oficio, definidas nun sitio só.

Wikidata dá centos de etiquetas distintas de ocupación, e unha lista de
centos non é un filtro: é outra lista. Cinco si se poden mirar.

Estaban escritas en `scripts/atlas-datos.py`, que é quen pinta o mapa. Pero
quen **escolle** que sesenta biografías caben na ficha dun concello é
`persoas.py`, no paquete de ingestión, e para escoller ben precisa saber a
que familia pertence cada quen. Copiar a táboa daría dúas táboas que se
desvían: viven aquí, e as dúas as len de aquí.
"""

from __future__ import annotations

# A táboa tiña cincuenta oficios e Wikidata dá centos. Contados contra as
# sete mil biografías que se serven, **un cuarto quedaba sen clasificar**, e
# non ao chou: os que caían eran sempre os mesmos. «investigador», «profesor
# universitario», «arqueólogo», «lingüista», «antropólogo» e «filósofo» son
# ciencia, e faltaban os seis. Por iso A Coruña, con mil cincocentas setenta
# e catro biografías, metía **unha soa** persoa de ciencia na súa ficha.

#
# E un fallo á letra: aquí poñía «director de cine» e Wikidata en galego di
# «director de cinema». Nunca coincidiu ningún.
FAMILIAS: dict[str, set[str]] = {
    "letras": {"escritor", "escritora", "poeta", "xornalista", "tradutor",
               "ensaísta", "dramaturgo", "novelista", "filólogo", "editor",
               "crítico literario", "bibliotecario", "cronista", "libreiro",
               "guionista", "articulista", "escritor de ciencia ficción",
               "lexicógrafo", "correspondente"},
    "artes": {"pintor", "escultor", "actor", "actriz", "músico", "compositor",
              "cantante", "director de cine", "director de cinema",
              "arquitecto", "fotógrafo", "debuxante", "bailarín",
              "gaiteiro", "cociñeiro", "deseñador", "gravador", "ourive",
              "director de teatro", "director de orquestra", "guitarrista",
              "pianista", "violinista", "humorista gráfico", "ilustrador",
              "cantautor", "produtor de cine", "ceramista", "organista",
              "artista", "coreógrafo", "actor de teatro", "actor de dobraxe"},
    "ciencia": {"científico", "médico", "matemático", "enxeñeiro", "bioloxía",
                "historiador", "xeógrafo", "astrónomo", "químico", "físico",
                "catedrático", "farmacéutico",
                "investigador", "profesor universitario", "arqueólogo",
                "lingüista", "antropólogo", "filósofo", "teólogo",
                "economista", "bioquímico", "xeólogo", "botánico",
                "naturalista", "psiquiatra", "cirurxián", "veterinario",
                "profesor", "profesor de ensino secundario", "pedagogo",
                "socioloxía", "sociólogo", "estatístico", "informático"},
    "poder": {"político", "avogado", "militar", "sacerdote católico", "bispo",
              "alcalde", "xuíz", "diplomático", "funcionario", "notario",
              "xurista", "sacerdote", "relixioso", "monxe", "abade",
              "arcebispo", "cardeal", "sacerdote católico latino",
              "deputado", "senador", "ministro", "gobernante", "nobre",
              "rei", "raíña", "conde", "embaixador", "fiscal", "policía",
              "aristócrata", "misioneiro", "monxa", "activista"},
    "pobo": {"maquis", "sindicalista", "mestre", "empresario", "futbolista",
             "deportista", "mariñeiro", "labrego", "emigrante", "obreiro",
             "comerciante", "carpinteiro", "industrial", "xastre",
             "canteiro", "pescador", "xornaleiro", "emprendedor",
             "ciclista", "piragüista", "remeiro", "atleta", "baloncestista",
             "balonmanista", "piloto de rally", "adestrador de fútbol",
             "explorador", "nadador", "xogador de balonmán", "banqueiro",
             "ferreiro", "panadeiro", "zapateiro", "muiñeiro", "taberneiro",
             "gandeiro", "curandeiro", "barbeiro", "árbitro de fútbol",
             "montañeiro", "xadrecista", "boxeador", "loitador"},
}

# O orde importa para as cotas: repártense por rolda, e nunha rolda alguén
# vai primeiro. Vai así porque é o orde no que se len as cinco pastillas.
ORDE = ["letras", "artes", "ciencia", "poder", "pobo"]


def familia_de(oficio: str | None) -> str | None:
    """A que familia pertence un oficio, ou ningunha se non está clasificado."""
    if not oficio:
        return None
    o = oficio.lower()
    for nome in ORDE:
        if o in FAMILIAS[nome]:
            return nome
    return None
