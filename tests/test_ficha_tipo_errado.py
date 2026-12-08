import pytest

from ia_conforme.ficha import FichaInvalida, de_dict


@pytest.mark.parametrize("bruto", [None, [], "texto", 3])
def test_de_dict_com_tipo_errado_levanta_ficha_invalida(bruto):
    with pytest.raises(FichaInvalida, match="esperava uma tabela"):
        de_dict(bruto, arquivo="x.toml")
