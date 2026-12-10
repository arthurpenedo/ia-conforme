import pytest

from ia_conforme.ficha import carregar, carregar_pasta


@pytest.mark.parametrize("funcao, arg", [(carregar, "caminho"), (carregar_pasta, "pasta")])
@pytest.mark.parametrize("valor", [None, 5, ["a.toml"]])
def test_caminho_de_tipo_errado_levanta_typeerror_claro(funcao, arg, valor):
    # antes: "argument should be a str or an os.PathLike object where __fspath__ returns a str"
    with pytest.raises(TypeError, match=f"{arg} precisa ser str ou Path"):
        funcao(valor)


def test_carregar_pasta_aceita_str(tmp_path):
    assert carregar_pasta(str(tmp_path)) == []
