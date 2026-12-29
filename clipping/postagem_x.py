"""Monta o texto do post e publica no X (antigo Twitter).

Preços da API do X no modelo pago por uso (docs.x.com, dez/2026):
  post sem link: US$ 0,015   |   post com link: US$ 0,20
Por isso o padrão é postar SEM link (o link fica no site).
"""

import os
import re
from datetime import datetime, timezone

from requests_oauthlib import OAuth1Session

ENDPOINT_POST = "https://api.x.com/2/tweets"
LIMITE_CARACTERES = 280
TAMANHO_LINK_NO_X = 23  # o X conta qualquer link como 23 caracteres

SEGREDOS_X = ("X_API_KEY", "X_API_SECRET", "X_ACCESS_TOKEN", "X_ACCESS_TOKEN_SECRET")


class ErroPostagem(Exception):
    pass


def credenciais_presentes() -> bool:
    return all(os.environ.get(nome) for nome in SEGREDOS_X)


def tamanho_no_x(texto: str) -> int:
    """Quantos caracteres o X conta: qualquer link vale 23."""
    return len(re.sub(r"https?://\S+", "x" * TAMANHO_LINK_NO_X, texto))


def montar_texto(noticia: dict, incluir_link: bool) -> str:
    """Título (Fonte) + resumo, cabendo em 280 caracteres."""
    titulo = noticia["titulo"]
    fonte = f" ({noticia['fonte']})"
    resumo = noticia.get("resumo", "")
    espaco = LIMITE_CARACTERES - (TAMANHO_LINK_NO_X + 2 if incluir_link else 0)

    if len(titulo) + len(fonte) > espaco:
        # Corta o título, mas mantém o nome do portal no final.
        titulo = titulo[: espaco - len(fonte) - 1].rstrip() + "…"
        resumo = ""
    cabecalho = titulo + fonte

    texto = cabecalho
    if resumo:
        sobra = espaco - len(cabecalho) - 2  # 2 = a linha em branco
        if sobra >= 40:  # só põe o resumo se couber um pedaço útil
            if len(resumo) > sobra:
                resumo = resumo[: sobra - 1].rsplit(" ", 1)[0] + "…"
            texto = f"{cabecalho}\n\n{resumo}"

    if incluir_link:
        texto = f"{texto}\n\n{noticia['link']}"
    return texto


def publicar(texto: str) -> str:
    """Publica o texto no X e devolve o id do post."""
    sessao = OAuth1Session(
        os.environ["X_API_KEY"],
        client_secret=os.environ["X_API_SECRET"],
        resource_owner_key=os.environ["X_ACCESS_TOKEN"],
        resource_owner_secret=os.environ["X_ACCESS_TOKEN_SECRET"],
    )
    resposta = sessao.post(ENDPOINT_POST, json={"text": texto}, timeout=30)
    if resposta.status_code != 201:
        raise ErroPostagem(f"X respondeu {resposta.status_code}: {resposta.text[:300]}")
    return resposta.json()["data"]["id"]


def posts_hoje(noticias: dict, fuso) -> int:
    hoje = datetime.now(fuso).date()
    return sum(
        1 for n in noticias.values()
        if n.get("postado_em")
        and datetime.fromisoformat(n["postado_em"]).astimezone(fuso).date() == hoje
    )


def escolher_para_postar(noticias: dict, novas: list[dict], aprovados: list[str], config: dict, fuso) -> list[dict]:
    """Decide quais notícias vão para o X nesta execução, conforme o modo."""
    x = config["x"]
    modo = x["modo"]

    if modo == "desligado":
        for n in novas:
            n["status_x"] = "desligado"
        return []

    vagas = min(x["max_posts_por_execucao"], x["max_posts_por_dia"] - posts_hoje(noticias, fuso))

    if modo == "aprovacao":
        for n in novas:
            n["status_x"] = "pendente"
        escolhidas = [
            noticias[id_] for id_ in aprovados
            if id_ in noticias and noticias[id_]["status_x"] in ("pendente", "erro")
        ]
        return escolhidas[: max(vagas, 0)]

    # modo "automatico": as mais recentes desta execução, até o limite
    novas_ordenadas = sorted(novas, key=lambda n: n["publicado_em"], reverse=True)
    escolhidas = novas_ordenadas[: max(vagas, 0)]
    for n in novas_ordenadas[len(escolhidas):]:
        n["status_x"] = "nao_selecionado"
    return escolhidas


def postar(escolhidas: list[dict], config: dict, simular: bool) -> list[str]:
    """Posta as notícias escolhidas. Com simular=True, só mostra o texto na tela."""
    erros = []
    if not escolhidas:
        return erros
    if not simular and not credenciais_presentes():
        return ["X: segredos da API do X não configurados; nada foi postado"]

    for noticia in escolhidas:
        texto = montar_texto(noticia, config["x"]["incluir_link"])
        if simular:
            print("\n--- SIMULAÇÃO: este post NÃO foi enviado ---")
            print(texto)
            print(f"({len(texto)} caracteres)")
            continue
        try:
            noticia["tweet_id"] = publicar(texto)
            noticia["status_x"] = "postado"
            noticia["postado_em"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        except Exception as erro:
            noticia["status_x"] = "erro"
            erros.append(f"X ({noticia['id']}): {erro}")
            break  # sem crédito, limite ou chave errada: para e tenta na próxima execução
    return erros
