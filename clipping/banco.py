"""Guarda as notícias já vistas num arquivo JSON (dados/noticias.json).

Cada notícia tem um "status_x" que diz o que aconteceu com ela no X:
  novo            -> acabou de chegar
  pendente        -> esperando aprovação (modo "aprovacao")
  postado         -> já foi postado no X
  nao_selecionado -> não entrou no limite de posts (modo "automatico")
  desligado       -> chegou com o X desligado
  erro            -> a postagem falhou
"""

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .configuracao import PASTA_PROJETO

ARQUIVO_DADOS = PASTA_PROJETO / "dados" / "noticias.json"


def carregar(caminho: Path = ARQUIVO_DADOS) -> dict:
    """Devolve {id: noticia}. Se o arquivo não existir, começa vazio."""
    if not caminho.exists():
        return {}
    with open(caminho, encoding="utf-8") as arquivo:
        return json.load(arquivo)


def salvar(noticias: dict, caminho: Path = ARQUIVO_DADOS) -> None:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    temporario = caminho.with_suffix(".tmp")
    with open(temporario, "w", encoding="utf-8") as arquivo:
        json.dump(noticias, arquivo, ensure_ascii=False, indent=1, sort_keys=True)
    temporario.replace(caminho)  # troca de uma vez, para não corromper o arquivo


def remover_antigas(noticias: dict, dias: int) -> int:
    """Apaga notícias coletadas há mais de `dias` dias. Devolve quantas saíram."""
    limite = datetime.now(timezone.utc) - timedelta(days=dias)
    antigas = [
        id_ for id_, n in noticias.items()
        if datetime.fromisoformat(n["coletado_em"]) < limite
    ]
    for id_ in antigas:
        del noticias[id_]
    return len(antigas)
