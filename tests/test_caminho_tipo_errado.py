import pytest

from ia_conforme.cli import main
from ia_conforme.ficha import carregar, carregar_pasta


@pytest.mark.parametrize("funcao, arg", [(carregar, "caminho"), (carregar_pasta, "pasta")])
@pytest.mark.parametrize("valor", [None, 5, ["a.toml"]])
def test_caminho_de_tipo_errado_levanta_typeerror_claro(funcao, arg, valor):
    # antes: "argument should be a str or an os.PathLike object where __fspath__ returns a str"
    with pytest.raises(TypeError, match=f"{arg} precisa ser str ou Path"):
        funcao(valor)


def test_carregar_pasta_com_arquivo_avisa_em_vez_de_devolver_lista_vazia(tmp_path):
    arq = tmp_path / "x.toml"
    arq.write_text("", encoding="utf-8")
    with pytest.raises(NotADirectoryError, match="é um arquivo, não uma pasta"):
        carregar_pasta(arq)


def test_demo_com_arquivo_no_lugar_da_pasta_sai_com_erro_2(tmp_path, capsys):
    arq = tmp_path / "x.toml"
    arq.write_text("", encoding="utf-8")
    assert main(["demo", str(arq), "--saida", str(tmp_path / "d.html")]) == 2
    assert "é um arquivo, não uma pasta" in capsys.readouterr().err


def test_carregar_pasta_aceita_str(tmp_path):
    assert carregar_pasta(str(tmp_path)) == []
