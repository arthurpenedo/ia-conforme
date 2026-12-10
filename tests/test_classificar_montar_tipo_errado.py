import pytest

from ia_conforme.checklist import montar
from ia_conforme.risco import classificar


@pytest.mark.parametrize("valor", [None, "x.toml", {"nome": "a"}])
def test_classificar_com_algo_que_nao_e_ficha_levanta_typeerror_claro(valor):
    with pytest.raises(TypeError, match="f precisa ser uma Ficha"):
        classificar(valor)


@pytest.mark.parametrize("valor", [None, "x.toml", {"nome": "a"}])
def test_montar_com_algo_que_nao_e_ficha_levanta_typeerror_claro(valor):
    with pytest.raises(TypeError, match="f precisa ser uma Ficha"):
        montar(valor, "alto")
