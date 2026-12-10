"""Probas do cruce de nomes da microtoponimia co Place Registry.

A táboa de alias mudouse a `alias.py` e as súas probas a `test_alias.py`:
estaba duplicada en dous conectores e ía por unha terceira copia (ADR-0055).
Aquí queda o que é propio da toponimia.
"""

from arquivo_nos_ingest.toponimia import _norm


def test_norm_quita_acentos_e_artigo():
    assert _norm("A Coruña") == "coruna"
    assert _norm("O Castro de Caldelas") == "castro de caldelas"
    assert _norm("  Cangas ") == "cangas"
