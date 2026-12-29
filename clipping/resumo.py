"""Escreve o resumo curto de cada notícia usando a API do Claude (Anthropic)."""

import os

import anthropic

INSTRUCOES = """Você escreve resumos para um clipping de notícias em português do Brasil.

Regras:
- Escreva com suas próprias palavras. Não copie frases do texto original.
- Use só as informações do título e do trecho recebidos. Não acrescente fatos, números ou nomes.
- Seja neutro: sem opinião, sem adjetivos de valor, sem sensacionalismo.
- Uma ou duas frases, no máximo {max_caracteres} caracteres no total.
- Não repita o título palavra por palavra.
- Responda apenas com o resumo, sem aspas e sem prefixos como "Resumo:".
- Se o trecho não trouxer informação além do título, responda exatamente: SEM_RESUMO"""


def ia_disponivel() -> bool:
    """True se existe alguma credencial da Anthropic no ambiente."""
    return bool(
        os.environ.get("ANTHROPIC_API_KEY")
        or os.environ.get("ANTHROPIC_AUTH_TOKEN")
        or os.environ.get("ANTHROPIC_PROFILE")
        or os.path.isdir(os.path.expanduser("~/.config/anthropic"))
    )


def resumir(cliente: anthropic.Anthropic, noticia: dict, modelo: str, max_caracteres: int) -> str:
    """Devolve o resumo da notícia, ou "" se não houver o que resumir."""
    if not noticia.get("descricao_rss"):
        return ""

    resposta = cliente.messages.create(
        model=modelo,
        max_tokens=1024,
        # "low" = o modelo pensa pouco: mais barato e suficiente para resumir.
        output_config={"effort": "low"},
        system=INSTRUCOES.format(max_caracteres=max_caracteres),
        messages=[{
            "role": "user",
            "content": (
                f"Portal: {noticia['fonte']}\n"
                f"Título: {noticia['titulo']}\n"
                f"Trecho: {noticia['descricao_rss']}"
            ),
        }],
    )

    # A IA pode recusar um pedido (stop_reason "refusal"): aí fica só a chamada.
    if resposta.stop_reason != "end_turn":
        return ""

    # A resposta pode trazer blocos de "pensamento" antes do texto: pegamos só o texto.
    texto = "".join(bloco.text for bloco in resposta.content if bloco.type == "text").strip()
    if not texto or "SEM_RESUMO" in texto:
        return ""
    if len(texto) > max_caracteres:
        texto = texto[: max_caracteres - 1].rsplit(" ", 1)[0] + "…"
    return texto


def resumir_todas(noticias: list[dict], config: dict) -> list[str]:
    """Preenche o campo "resumo" das notícias. Devolve a lista de erros."""
    ia = config["ia"]
    erros = []
    if not ia["usar_resumo"]:
        return erros
    if not ia_disponivel():
        return ["IA: nenhuma credencial da Anthropic encontrada; publicando só as chamadas"]

    cliente = anthropic.Anthropic()
    for noticia in noticias:
        try:
            noticia["resumo"] = resumir(cliente, noticia, ia["modelo"], ia["max_caracteres_resumo"])
        except anthropic.AuthenticationError:
            erros.append("IA: chave da Anthropic inválida; publicando só as chamadas")
            break
        except anthropic.APIStatusError as erro:
            # 402/400 de saldo, 429 de limite, 5xx do servidor: segue sem resumo
            erros.append(f"IA ({noticia['fonte']}): erro {erro.status_code}")
            if erro.status_code in (400, 402, 403):
                break  # provavelmente sem crédito ou sem permissão: não insiste
        except anthropic.APIConnectionError:
            erros.append("IA: sem conexão com a API da Anthropic")
            break
    return erros
