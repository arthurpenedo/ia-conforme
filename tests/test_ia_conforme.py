from pathlib import Path

import pytest

from ia_conforme.checklist import montar, pendencias
from ia_conforme.cli import main
from ia_conforme.ficha import FichaInvalida, carregar, carregar_pasta, de_dict
from ia_conforme.relatorio import avaliar, avaliar_todas, relatorio_md
from ia_conforme.risco import classificar

EXEMPLOS = Path(__file__).resolve().parent.parent / "exemplos"


@pytest.mark.parametrize("extra", [
    {"dominio": ["credito"]}, {"decisao": {"a": 1}}, {"publico": 3},
    {"supervisao_humana": [1]}, {"nome": ["a"]}, {"finalidade": {"a": 1}},
])
def test_campo_de_tipo_errado_vira_ficha_invalida_e_nao_traceback(extra):
    with pytest.raises(FichaInvalida):
        de_dict({"nome": "x", "finalidade": "y", **extra})


def test_ficha_toml_com_bom_carrega(tmp_path):
    arq = tmp_path / "a.toml"
    arq.write_bytes(b'\xef\xbb\xbfnome = "x"\nfinalidade = "y"\n')
    assert carregar(arq).nome == "x"


def ficha(**kw):
    base = {"nome": "x", "finalidade": "y"}
    base.update(kw)
    return de_dict(base)


def test_minimo():
    assert classificar(ficha()).nivel == "minimo"


def test_dados_pessoais_viram_limitado():
    assert classificar(ficha(dados_pessoais=True)).nivel == "limitado"


def test_publico_externo_limitado():
    assert classificar(ficha(publico="clientes")).nivel == "limitado"


def test_dominio_sensivel_com_decisao_e_alto():
    r = classificar(ficha(dominio="credito", decisao="apoia"))
    assert r.nivel == "alto"
    assert "crédito" in r.motivos[0]


def test_dominio_sensivel_sem_decisao_nao_e_alto():
    assert classificar(ficha(dominio="saude")).nivel == "minimo"


def test_decisao_automatica_com_dados_pessoais_e_alto():
    assert classificar(ficha(decisao="automatica", dados_pessoais=True)).nivel == "alto"


def test_pontuacao_social_e_vedado():
    assert classificar(ficha(pontuacao_social=True)).nivel == "vedado"


def test_emocoes_no_trabalho_vedado_mas_em_atendimento_limitado():
    assert classificar(ficha(reconhecimento_emocoes=True, dominio="emprego")).nivel == "vedado"
    assert classificar(ficha(reconhecimento_emocoes=True, dominio="atendimento")).nivel == "limitado"


def test_manipulacao_e_vedada():
    assert classificar(ficha(manipulacao=True)).nivel == "vedado"


def test_biometria_so_e_vedada_em_seguranca_publica():
    assert classificar(ficha(biometria_identificacao=True, dominio="seguranca_publica")).nivel == "vedado"
    r = classificar(ficha(biometria_identificacao=True, dominio="atendimento"))
    assert r.nivel == "alto"
    assert any("biométrica" in m for m in r.motivos)


def test_dado_sensivel_ou_crianca_em_decisao_e_alto():
    assert classificar(ficha(dados_sensiveis=True, decisao="apoia")).nivel == "alto"
    assert classificar(ficha(criancas=True, dados_pessoais=True, decisao="apoia")).nivel == "alto"
    # sem decisão, só dado pessoal: continua limitado
    assert classificar(ficha(criancas=True, dados_pessoais=True)).nivel == "limitado"


def test_apoio_a_decisao_sem_dado_pessoal_e_limitado():
    r = classificar(ficha(decisao="apoia"))
    assert r.nivel == "limitado"
    assert any("apoia decisões" in m for m in r.motivos)


def test_vedado_vence_alto():
    r = classificar(ficha(manipulacao=True, decisao="automatica", dados_pessoais=True))
    assert r.nivel == "vedado"


def test_checklist_alto_cobra_todos_os_controles():
    f = ficha(dominio="emprego", decisao="automatica", dados_pessoais=True)
    itens = montar(f, "alto")
    assert len(itens) == 7
    assert len(pendencias(itens)) == 7


def test_checklist_supervisao_so_vale_antes_da_decisao():
    f = ficha(dominio="credito", decisao="apoia", supervisao_humana="amostral")
    sup = next(i for i in montar(f, "alto") if i.campo == "supervisao_humana")
    assert not sup.ok
    f2 = ficha(dominio="credito", decisao="apoia", supervisao_humana="antes_da_decisao")
    assert next(i for i in montar(f2, "alto") if i.campo == "supervisao_humana").ok


def test_checklist_vedado_vazio_e_minimo_sem_exigencia():
    assert montar(ficha(), "minimo") == []
    assert montar(ficha(pontuacao_social=True), "vedado") == []


def test_ficha_invalida():
    with pytest.raises(FichaInvalida):
        de_dict({"nome": "x"})
    with pytest.raises(FichaInvalida):
        de_dict({"nome": "x", "finalidade": "y", "decisao": "talvez"})
    with pytest.raises(FichaInvalida):
        de_dict({"nome": "x", "finalidade": "y", "dados_pessoais": "sim"})
    with pytest.raises(FichaInvalida):
        de_dict({"nome": "x", "finalidade": "y", "campo_novo": 1})


def test_exemplos_classificacao_esperada():
    por_nome = {a.ficha.nome: a for a in map(avaliar, carregar_pasta(EXEMPLOS))}
    esperado = {
        "agente-banco": "alto",
        "lgpd-guard": "limitado",
        "triagem-curriculos": "alto",
        "score-credito": "alto",
        "resumo-reunioes": "minimo",
        "pontuacao-moral": "vedado",
    }
    assert {n: a.risco.nivel for n, a in por_nome.items()} == esperado
    assert por_nome["score-credito"].pendencias == []
    assert len(por_nome["triagem-curriculos"].pendencias) == 5


def test_toml_quebrado_cita_o_arquivo(tmp_path):
    from ia_conforme.ficha import carregar

    arq = tmp_path / "quebrada.toml"
    arq.write_text('nome = "x\nfinalidade = ', encoding="utf-8")
    with pytest.raises(FichaInvalida, match=r"quebrada\.toml: TOML inválido"):
        carregar(arq)


def test_cli_modelo_imprime_ficha_em_branco(capsys):
    from ia_conforme.cli import MODELO

    assert main(["modelo"]) == 0
    assert capsys.readouterr().out == MODELO


def test_ordenacao_pior_primeiro():
    ordem = [a.ficha.nome for a in avaliar_todas(carregar_pasta(EXEMPLOS))]
    assert ordem[0] == "pontuacao-moral"
    assert ordem[-1] == "resumo-reunioes"


def test_relatorio_tem_tabela_e_checklist():
    md = relatorio_md(avaliar_todas(carregar_pasta(EXEMPLOS)))
    assert "| triagem-curriculos | ALTO | 5/7 |" in md
    assert "- [ ] Avaliação de impacto" in md
    assert "6 sistemas avaliados" in md


def test_cli_saida_e_falhar_se(tmp_path, capsys):
    saida = tmp_path / "r.md"
    assert main(["avaliar", str(EXEMPLOS), "--saida", str(saida)]) == 0
    assert saida.read_text(encoding="utf-8").startswith("# Inventário")
    assert main(["avaliar", str(EXEMPLOS), "--falhar-se", "vedado"]) == 1
    assert main(["avaliar", str(EXEMPLOS / "resumo-reunioes.toml"), "--falhar-se", "alto"]) == 0


def test_cli_erros(tmp_path, capsys):
    assert main(["avaliar", str(tmp_path)]) == 2
    ruim = tmp_path / "ruim.toml"
    ruim.write_text('nome = "x"\n', encoding="utf-8")
    assert main(["avaliar", str(ruim)]) == 2


def test_condicao_desconhecida_levanta_erro(monkeypatch):
    from ia_conforme import checklist

    monkeypatch.setattr(checklist, "CONTROLES", [("x", "descricao", {"alto"}, "inexistente")])
    with pytest.raises(ValueError, match="condição desconhecida"):
        checklist.montar(de_dict({"nome": "x", "finalidade": "y"}), "alto")


def test_ficha_fora_de_utf8_vira_ficha_invalida(tmp_path):
    import pytest

    from ia_conforme.ficha import FichaInvalida, carregar

    arq = tmp_path / "ruim.toml"
    arq.write_bytes('nome = "café"\n'.encode("latin-1"))
    with pytest.raises(FichaInvalida, match="UTF-8"):
        carregar(arq)


def test_cli_caminho_inexistente_diz_que_nao_existe(tmp_path, capsys):
    assert main(["avaliar", str(tmp_path / "fichass")]) == 2
    assert "caminho não existe" in capsys.readouterr().err


def test_cli_saida_em_pasta_inexistente_cria_a_pasta(tmp_path):
    saida = tmp_path / "novo" / "sub" / "r.md"
    assert main(["avaliar", str(EXEMPLOS), "--saida", str(saida)]) == 0
    assert saida.read_text(encoding="utf-8").strip()


def test_cli_saida_apontando_para_pasta_devolve_2(tmp_path, capsys):
    assert main(["avaliar", str(EXEMPLOS), "--saida", str(tmp_path)]) == 2
    assert "não consegui gravar" in capsys.readouterr().err
    assert main(["demo", str(EXEMPLOS), "--saida", str(tmp_path)]) == 2
    assert "não consegui gravar" in capsys.readouterr().err


def test_cli_saida_dentro_de_arquivo_devolve_2_sem_traceback(tmp_path, capsys):
    arq = tmp_path / "arq.txt"
    arq.write_text("x", encoding="utf-8")
    assert main(["avaliar", str(EXEMPLOS), "--saida", str(arq / "r.md")]) == 2
    assert main(["demo", str(EXEMPLOS), "--saida", str(arq / "i.html")]) == 2
    assert "não consegui gravar" in capsys.readouterr().err
