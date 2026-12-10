"""Ficha padrão de um sistema de IA, lida de um arquivo TOML."""

from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path

DOMINIOS = {
    "credito",
    "emprego",
    "educacao",
    "saude",
    "seguranca_publica",
    "justica",
    "servicos_essenciais",
    "atendimento",
    "marketing",
    "interno",
    "outro",
}

DECISOES = {"nenhuma", "apoia", "automatica"}
SUPERVISAO = {"nenhuma", "amostral", "antes_da_decisao"}
PUBLICOS = {"interno", "clientes", "publico_geral"}


class FichaInvalida(ValueError):
    """A ficha não segue o formato esperado."""


@dataclass
class Ficha:
    nome: str
    finalidade: str
    dominio: str = "outro"
    publico: str = "interno"
    dados_pessoais: bool = False
    dados_sensiveis: bool = False
    criancas: bool = False
    decisao: str = "nenhuma"
    supervisao_humana: str = "nenhuma"
    # práticas vedadas ou sensíveis
    manipulacao: bool = False
    pontuacao_social: bool = False
    biometria_identificacao: bool = False
    reconhecimento_emocoes: bool = False
    # controles já existentes
    avaliacao_impacto: bool = False
    registro_decisoes: bool = False
    teste_vies: bool = False
    transparencia_usuario: bool = False
    canal_contestacao: bool = False
    base_legal_lgpd: bool = False
    modelo_proprio: bool = False
    modelos_terceiros: list[str] = field(default_factory=list)
    arquivo: str = ""


_BOOLS = [
    "dados_pessoais", "dados_sensiveis", "criancas", "manipulacao", "pontuacao_social",
    "biometria_identificacao", "reconhecimento_emocoes", "avaliacao_impacto",
    "registro_decisoes", "teste_vies", "transparencia_usuario", "canal_contestacao",
    "base_legal_lgpd", "modelo_proprio",
]


def _checar_enum(campo: str, valor: str, validos: set[str]) -> None:
    if not isinstance(valor, str) or valor not in validos:  # lista/tabela no TOML não é hashable
        raise FichaInvalida(f"{campo}={valor!r} inválido; use um de: {', '.join(sorted(validos))}")


def _caminho(valor, arg: str) -> Path:
    if not isinstance(valor, (str, Path)):
        msg = f"{arg} precisa ser str ou Path, não {type(valor).__name__}"
        raise TypeError(msg)
    return Path(valor)


def carregar(caminho: str | Path) -> Ficha:
    caminho = _caminho(caminho, "caminho")
    try:
        # utf-8-sig: o Bloco de Notas grava BOM, que o tomllib recusa na primeira linha
        bruto = tomllib.loads(caminho.read_bytes().decode("utf-8-sig"))
    except tomllib.TOMLDecodeError as e:
        raise FichaInvalida(f"{caminho.name}: TOML inválido ({e})") from e
    except UnicodeDecodeError as e:
        raise FichaInvalida(f"{caminho.name}: arquivo não está em UTF-8 ({e.reason})") from e
    return de_dict(bruto, arquivo=caminho.name)


def de_dict(bruto: dict, arquivo: str = "") -> Ficha:
    if not isinstance(bruto, dict):
        raise FichaInvalida(f"{arquivo or 'ficha'}: esperava uma tabela de campos, veio {type(bruto).__name__}")
    for obrigatorio in ("nome", "finalidade"):
        if not str(bruto.get(obrigatorio, "")).strip():
            raise FichaInvalida(f"{arquivo or 'ficha'}: campo obrigatório ausente: {obrigatorio}")
        if not isinstance(bruto[obrigatorio], str):
            raise FichaInvalida(f"{arquivo or 'ficha'}: {obrigatorio} deve ser um texto")
    desconhecidos = set(bruto) - set(Ficha.__dataclass_fields__) - {"arquivo"}
    if desconhecidos:
        raise FichaInvalida(f"{arquivo or 'ficha'}: campos desconhecidos: {', '.join(sorted(desconhecidos))}")
    for campo in _BOOLS:
        if campo in bruto and not isinstance(bruto[campo], bool):
            raise FichaInvalida(f"{arquivo or 'ficha'}: {campo} deve ser true ou false")
    terceiros = bruto.get("modelos_terceiros", [])
    if not isinstance(terceiros, list) or not all(isinstance(m, str) for m in terceiros):
        raise FichaInvalida(f"{arquivo or 'ficha'}: modelos_terceiros deve ser uma lista de textos")
    ficha = Ficha(**{k: v for k, v in bruto.items() if k != "arquivo"}, arquivo=arquivo)
    _checar_enum("dominio", ficha.dominio, DOMINIOS)
    _checar_enum("decisao", ficha.decisao, DECISOES)
    _checar_enum("supervisao_humana", ficha.supervisao_humana, SUPERVISAO)
    _checar_enum("publico", ficha.publico, PUBLICOS)
    return ficha


def carregar_pasta(pasta: str | Path) -> list[Ficha]:
    pasta = _caminho(pasta, "pasta")
    if pasta.is_file():  # antes devolvia [] calada, como se a pasta não tivesse fichas
        raise NotADirectoryError(f"{pasta} é um arquivo, não uma pasta")
    arquivos = sorted(pasta.glob("*.toml"))
    return [carregar(a) for a in arquivos]
