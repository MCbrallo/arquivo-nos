"""Probas da táboa de alias de concello, compartida por todos os conectores.

Estaba en `test_toponimia.py` porque a táboa vivía alí. Mudouse a `alias.py`
cando a terceira copia estaba a piques de nacer (ADR-0055), e as probas van
onde vai o código.
"""

from arquivo_nos_ingest.alias import ALIAS_CONCELLO, MOTIVO, aplicar, normalizar


def test_normalizar_quita_acentos_e_artigo():
    assert normalizar("A Coruña") == "coruna"
    assert normalizar("O Castro de Caldelas") == "castro de caldelas"
    assert normalizar("  Cangas ") == "cangas"
    assert normalizar("Oza-Cesuras") == "oza cesuras"


def test_alias_de_forma_curta():
    """As formas curtas de uso común, que non son erros da fonte.

    O IDEG di «Cangas de Morrazo» e todo o mundo di «Cangas». Se o IDEG
    cambiase de nomes, esta proba avisa de revisar a táboa.
    """
    assert ALIAS_CONCELLO[normalizar("Cangas")] == "36008"
    assert ALIAS_CONCELLO[normalizar("Alfoz")] == "27002"
    assert ALIAS_CONCELLO[normalizar("Castro Caldelas")] == "32023"


def test_alias_de_concellos_desaparecidos():
    """Os que se fusionaron cóntanse no concello que os sucedeu.

    Unha ficha de 1936 que di «Cerdedo» non está mal: cambiou o mapa, non o
    dato. Sen estes alias perdíanse 524 fichas de Nomes e Voces.
    """
    assert ALIAS_CONCELLO[normalizar("Cerdedo")] == "36902"
    assert ALIAS_CONCELLO[normalizar("Cotobade")] == "36902"
    assert ALIAS_CONCELLO[normalizar("Cesuras")] == "15902"
    assert ALIAS_CONCELLO[normalizar("Oza dos Ríos")] == "15902"


def test_cada_alias_di_por_que_existe():
    """Un alias sen motivo é un parche que ninguén se atreverá a tocar."""
    assert set(MOTIVO) == set(ALIAS_CONCELLO)
    for alias, motivo in MOTIVO.items():
        assert motivo, f"o alias «{alias}» non di por que existe"


def test_os_alias_non_pisan_nomes_lexitimos():
    # «Castro de Rei», «Castroverde» e «Ponte Caldelas» existen de seu: os
    # alias non poden capturalos por accidente.
    for nome in ("Castro de Rei", "Castroverde", "Ponte Caldelas", "A Veiga"):
        assert normalizar(nome) not in ALIAS_CONCELLO


def test_aplicar_non_sobrescribe_un_nome_oficial():
    """Se «Cangas» chegase a ser un concello propio, o alias apártase só."""
    mapa = {"cangas": "99999"}
    aplicar(mapa)
    assert mapa["cangas"] == "99999"
    # E o que non estaba, engádese.
    assert mapa["cerdedo"] == "36902"


def test_artigo_ao_final_como_o_escriben_os_catalogos():
    """«Fonsagrada, A» é a mesma que «A Fonsagrada».

    Os catálogos moven o artigo detrás para alfabetizar pola inicial do nome.
    Sen isto perdíanse 113 gravacións do arquivo do Museo do Pobo, 65 delas
    da Fonsagrada soa.
    """
    assert normalizar("Fonsagrada, A") == normalizar("A Fonsagrada") == "fonsagrada"
    assert normalizar("Neves, As") == normalizar("As Neves") == "neves"
    assert normalizar("Incio, O") == normalizar("O Incio") == "incio"
    # E non se leva por diante unha coma lexítima.
    assert normalizar("Cerdedo-Cotobade") == "cerdedo cotobade"


def test_as_pontes_forma_curta():
    """«As Pontes» é As Pontes de García Rodríguez, e o alias compróbase
    contra o índice pola porta de asignacións, non de memoria (ADR-0061)."""
    assert ALIAS_CONCELLO[normalizar("As Pontes")] == "15070"
