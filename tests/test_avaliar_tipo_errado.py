from pathlib import Path

import pytest

from ia_conforme.ficha import carregar_pasta
from ia_conforme.relatorio import avaliar, avaliar_todas, relatorio_md

EXEMPLOS = Path(__file__).resolve().parent.parent / "exemplos"


@pytest.mark.parametrize("valor", [None, "x.toml", {"nome": "a"}])
def test_avaliar_com_algo_que_nao_e_ficha_levanta_typeerror_claro(valor):
    # antes: AttributeError "'NoneType' object has no attribute 'manipulacao'"
    with pytest.raises(TypeError, match="f precisa ser uma Ficha"):
        avaliar(valor)


@pytest.mark.parametrize("valor", [None, "abc", 5])
def test_avaliar_todas_com_algo_que_nao_e_lista_levanta_typeerror_claro(valor):
    with pytest.raises(TypeError, match="fichas precisa ser uma lista de Ficha"):
        avaliar_todas(valor)


@pytest.mark.parametrize("valor", [None, "abc"])
def test_relatorio_md_com_algo_que_nao_e_lista_levanta_typeerror_claro(valor):
    with pytest.raises(TypeError, match="avaliacoes precisa ser uma lista de Avaliacao"):
        relatorio_md(valor)


def test_avaliar_todas_aceita_lista_e_tupla_de_fichas():
    fichas = carregar_pasta(EXEMPLOS)
    assert len(avaliar_todas(tuple(fichas))) == len(fichas) > 0
    assert avaliar(fichas[0]).ficha is fichas[0]
