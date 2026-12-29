"""Lê o arquivo config.toml e devolve um dicionário com as configurações."""

import os
import tomllib
from pathlib import Path

PASTA_PROJETO = Path(__file__).resolve().parent.parent
ARQUIVO_CONFIG = PASTA_PROJETO / "config.toml"

MODOS_X = ("desligado", "aprovacao", "automatico")


def carregar_env(caminho: Path = PASTA_PROJETO / ".env") -> None:
    """Lê as chaves do arquivo .env (uso local). No GitHub, elas vêm dos Secrets."""
    if not caminho.exists():
        return
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if not linha or linha.startswith("#") or "=" not in linha:
            continue
        nome, valor = linha.split("=", 1)
        valor = valor.strip().strip('"').strip("'")
        if valor:
            os.environ.setdefault(nome.strip(), valor)


def carregar_config(caminho: Path = ARQUIVO_CONFIG) -> dict:
    carregar_env()
    with open(caminho, "rb") as arquivo:
        config = tomllib.load(arquivo)

    modo = config["x"]["modo"]
    if modo not in MODOS_X:
        raise ValueError(
            f'Em config.toml, [x] modo = "{modo}" não é válido. '
            f"Use um destes: {', '.join(MODOS_X)}"
        )
    return config
