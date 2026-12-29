"""Coleta as notícias dos feeds RSS dos portais."""

import hashlib
import html
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

import feedparser
import requests

# Identifica o robô para os portais. Troque o texto entre parênteses
# por um endereço de contato seu (o site do clipping, por exemplo).
USER_AGENT = "ClippingNoticiasBot/1.0 (+site do clipping)"


def limpar_texto(texto: str) -> str:
    """Tira tags HTML, códigos como &amp; e espaços repetidos."""
    texto = re.sub(r"<[^>]+>", " ", texto or "")
    texto = html.unescape(texto)
    return re.sub(r"\s+", " ", texto).strip()


def normalizar_link(link: str) -> str:
    """Tira parâmetros de rastreamento (?utm_...) para não duplicar a mesma matéria."""
    partes = urlsplit(link.strip())
    return urlunsplit((partes.scheme, partes.netloc.lower(), partes.path, "", ""))


def gerar_id(link: str) -> str:
    return hashlib.sha1(normalizar_link(link).encode("utf-8")).hexdigest()[:10]


def baixar_feed(url: str, timeout: int) -> bytes:
    """Baixa o feed. Aceita também um caminho de arquivo local (usado nos testes)."""
    if not url.startswith(("http://", "https://")):
        return Path(url).read_bytes()
    resposta = requests.get(url, timeout=timeout, headers={"User-Agent": USER_AGENT})
    resposta.raise_for_status()
    return resposta.content


def data_da_entrada(entrada) -> str:
    """Data de publicação em UTC (texto ISO). Se o feed não tiver, usa agora."""
    struct = entrada.get("published_parsed") or entrada.get("updated_parsed")
    if struct:
        momento = datetime(*struct[:6], tzinfo=timezone.utc)
    else:
        momento = datetime.now(timezone.utc)
    return momento.isoformat(timespec="seconds")


def coletar_fonte(fonte: dict, max_itens: int, timeout: int) -> list[dict]:
    """Lê um feed e devolve uma lista de notícias no formato do projeto."""
    conteudo = baixar_feed(fonte["url"], timeout)
    feed = feedparser.parse(conteudo)
    if feed.bozo and not feed.entries:
        raise ValueError(f"o feed não pôde ser lido ({feed.bozo_exception})")

    agora = datetime.now(timezone.utc).isoformat(timespec="seconds")
    noticias = []
    for entrada in feed.entries[:max_itens]:
        titulo = limpar_texto(entrada.get("title", ""))
        link = (entrada.get("link") or "").strip()
        if not titulo or not link:
            continue
        noticias.append({
            "id": gerar_id(link),
            "fonte": fonte["nome"],
            "titulo": titulo,
            "link": link,
            "publicado_em": data_da_entrada(entrada),
            "coletado_em": agora,
            # Texto do próprio feed: usado só para a IA escrever o resumo,
            # e apagado logo depois (não vai para o site nem para o X).
            "descricao_rss": limpar_texto(entrada.get("summary", ""))[:1500],
            "resumo": "",
            "status_x": "novo",
        })
    return noticias


def coletar_todas(config: dict, ja_vistas: dict) -> tuple[list[dict], list[str]]:
    """Coleta todas as fontes ativas.

    Devolve (notícias novas, lista de erros). Um portal fora do ar não
    derruba a execução: o erro é anotado e as outras fontes seguem.
    """
    geral = config["geral"]
    titulos_vistos = {(n["fonte"], n["titulo"].lower()) for n in ja_vistas.values()}
    ids_vistos = set(ja_vistas)
    novas, erros = [], []

    for fonte in config["fontes"]:
        if not fonte.get("ativa", True):
            continue
        try:
            itens = coletar_fonte(fonte, geral["max_itens_por_fonte"], geral["timeout_segundos"])
        except Exception as erro:  # qualquer falha de rede ou de formato
            erros.append(f"{fonte['nome']}: {erro}")
            continue

        for item in itens:
            chave_titulo = (item["fonte"], item["titulo"].lower())
            if item["id"] in ids_vistos or chave_titulo in titulos_vistos:
                continue  # já temos essa notícia
            novas.append(item)
            ids_vistos.add(item["id"])
            titulos_vistos.add(chave_titulo)

    return novas, erros
