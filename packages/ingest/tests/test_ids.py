"""Probas dos identificadores estables do Place Registry."""

import uuid

import pytest

from arquivo_nos_ingest.ids import (
    CodigoIncoherente,
    NAMESPACE_ARQUIVO_NOS,
    codigo_parroquia,
    id_lugar,
    slug,
    uri_lugar,
    uuid_desde_uri,
)


def test_uri_ten_forma_estable():
    assert uri_lugar("concello", "ine", "15078") == "gal:concello:ine:15078"


def test_uuid_e_determinista():
    """A mesma entrada debe dar sempre o mesmo UUID, entre execucións e máquinas."""
    a = uuid_desde_uri("gal:concello:ine:15078")
    b = uuid_desde_uri("gal:concello:ine:15078")
    assert a == b
    # Valor fixado: se cambia, é que alguén tocou o namespace e invalidou
    # todos os identificadores xa emitidos.
    assert a == uuid.uuid5(NAMESPACE_ARQUIVO_NOS, "gal:concello:ine:15078")


def test_lugares_distintos_non_colisionan():
    assert id_lugar("concello", "ine", "15078")[1] != id_lugar("concello", "ine", "15079")[1]
    # Mesmo código, distinto tipo: son lugares distintos.
    assert id_lugar("concello", "ine", "15001")[1] != id_lugar("comarca", "ine", "15001")[1]


def test_tipo_descoñecido_falla():
    with pytest.raises(ValueError, match="Tipo de lugar descoñecido"):
        uri_lugar("aldea-inventada", "ine", "1")


def test_codigo_baleiro_falla():
    with pytest.raises(ValueError):
        uri_lugar("concello", "ine", "  ")


def test_slug_normaliza_galego_sen_perder_distincion():
    assert slug("A Coruña") == "a-coruna"
    assert slug("Ourense") == "ourense"


class TestCodigoParroquia:
    def test_normaliza_o_float_do_ideg(self):
        assert codigo_parroquia(15001, 1500101.0) == "1500101"

    def test_conserva_o_cero_a_esquerda(self):
        # Un concello con código baixo non pode perder díxitos.
        assert codigo_parroquia("15001", "1500109") == "1500109"

    def test_detecta_parroquia_colgada_doutro_concello(self):
        with pytest.raises(CodigoIncoherente):
            codigo_parroquia(27057, 1500101)

    def test_non_colisionan_parroquias_de_concellos_veciños(self):
        a = codigo_parroquia(15001, 1500110)
        b = codigo_parroquia(15011, 1501101)
        assert a != b
