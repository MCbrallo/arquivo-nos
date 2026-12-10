"""
Probas do rexistro de fontes e da porta legal.

Estas probas son o garda-raís do principio Regra do proxecto: fonte antes que
afirmación. Se algunha delas se relaxa, o sistema perde a súa garantía.
"""

import pytest

from arquivo_nos_ingest.fontes import (
    Estado,
    FonteNonUtilizable,
    Licenza,
    RexistroFontes,
    ditame_descarga,
    fonte_utilizable,
)


@pytest.fixture(scope="module")
def rexistro():
    return RexistroFontes.cargar()


class TestRexistro:
    def test_carga_e_ten_contido(self, rexistro):
        assert len(rexistro) >= 20

    def test_toda_fonte_ten_autoridade_e_licenza(self, rexistro):
        for f in rexistro:
            assert f.autoridade, f"{f.id} sen autoridade"
            assert f.licenza.id, f"{f.id} sen licenza"

    def test_toda_fonte_verificada_ten_data_de_proba(self, rexistro):
        for f in rexistro.por_estado(Estado.VERIFICADA):
            assert f.bruto.get("verificacion", {}).get("probada_o"), (
                f"{f.id}: declárase verificada pero non rexistra cando se probou"
            )

    def test_toda_fonte_bloqueada_explica_o_motivo_e_a_accion(self, rexistro):
        for f in rexistro.por_estado(Estado.BLOQUEADA):
            assert f.bloqueo and f.bloqueo.get("motivo"), f"{f.id} sen motivo"
            assert f.bloqueo.get("accion"), f"{f.id} sen acción de desbloqueo"

    def test_columna_vertebral_territorial_esta_verificada(self, rexistro):
        f = rexistro["ideg-limites-administrativos"]
        assert f.estado is Estado.VERIFICADA
        assert f.licenza.verificada
        assert f.bruto["capas"]["concellos"]["entidades"] == 313
        assert f.bruto["capas"]["parroquias"]["entidades"] == 3785

    def test_fonte_non_rexistrada_falla(self, rexistro):
        with pytest.raises(KeyError):
            rexistro["fonte-que-non-existe"]


class TestPortaLegal:
    def test_deixa_pasar_unha_fonte_verificada(self, rexistro):
        fonte_utilizable(rexistro["ideg-limites-administrativos"])

    def test_bloquea_fonte_sen_credencial(self, rexistro):
        with pytest.raises(FonteNonUtilizable, match="bloqueada"):
            fonte_utilizable(rexistro["meteogalicia-meteosix"])

    def test_bloquea_fonte_con_licenza_sen_verificar(self, rexistro):
        # Alcanzable tecnicamente non é o mesmo que utilizable legalmente.
        # O Catastro responde perfectamente e segue pechado: os seus termos de
        # reutilización aínda non se leron.
        with pytest.raises(FonteNonUtilizable, match="licenza"):
            fonte_utilizable(rexistro["catastro-inspire-wfs"])

    def test_hai_polo_menos_unha_fonte_coa_licenza_sen_verificar(self, rexistro):
        """
        Garda-raís contra o optimismo: se algún día todas as licenzas figuran
        verificadas, esta proba obriga a comprobar que é certo e non que
        alguén marcou o campo para quitar ruído.
        """
        sen_verificar = [f.id for f in rexistro if not f.licenza.verificada]
        assert sen_verificar, (
            "Todas as licenzas figuran verificadas. Confírmao a man antes de "
            "borrar esta proba."
        )


class TestDitameDeLicenzas:
    CC_SA = Licenza(id="CC-BY-SA-4.0", verificada=True, compartir_igual=True,
                    redistribucion=True, atribucion_obrigatoria="Fonte dos datos: Xunta de Galicia")
    ODBL = Licenza(id="ODbL-1.0", verificada=True, compartir_igual=True,
                   redistribucion=True, atribucion_obrigatoria="© colaboradores de OpenStreetMap")
    CC_BY = Licenza(id="CC-BY-4.0", verificada=True, redistribucion=True,
                    atribucion_obrigatoria="© IGN")

    def test_rexeita_mesturar_dous_copyleft_incompatibles(self):
        d = ditame_descarga([self.CC_SA, self.ODBL])
        assert not d.compatible
        assert "Copyleft incompatibles" in d.motivo

    def test_admite_cc_by_dentro_de_cc_by_sa_e_propaga_a_licenza(self):
        d = ditame_descarga([self.CC_SA, self.CC_BY])
        assert d.compatible
        assert d.licenza_resultante == "CC-BY-SA-4.0"

    def test_xunta_todas_as_atribucions_obrigatorias(self):
        d = ditame_descarga([self.CC_SA, self.CC_BY])
        assert "Fonte dos datos: Xunta de Galicia" in d.atribucions
        assert "© IGN" in d.atribucions

    def test_rexeita_licenzas_sen_verificar(self):
        d = ditame_descarga([self.CC_SA, Licenza(id="pendente", verificada=False)])
        assert not d.compatible
        assert "sen verificar" in d.motivo

    def test_rexeita_se_algunha_prohibe_redistribuir(self):
        d = ditame_descarga([self.CC_BY, Licenza(id="restrinxida", verificada=True,
                                                 redistribucion=False)])
        assert not d.compatible

    def test_lista_baleira_non_e_admisible(self):
        assert not ditame_descarga([]).compatible
