"""Gera o site estático (pasta site/) a partir das notícias guardadas."""

import shutil
from datetime import datetime
from itertools import groupby

from jinja2 import Environment, FileSystemLoader, select_autoescape

from .configuracao import PASTA_PROJETO
from .postagem_x import montar_texto, tamanho_no_x

PASTA_TEMPLATES = PASTA_PROJETO / "templates"
PASTA_SITE = PASTA_PROJETO / "site"

MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
         "agosto", "setembro", "outubro", "novembro", "dezembro"]


def data_por_extenso(data) -> str:
    return f"{data.day} de {MESES[data.month - 1]} de {data.year}"


def gerar_site(noticias: dict, config: dict, fuso) -> None:
    ambiente = Environment(
        loader=FileSystemLoader(PASTA_TEMPLATES),
        autoescape=select_autoescape(["html"]),  # protege contra HTML vindo dos feeds
    )

    itens = []
    for n in noticias.values():
        local = datetime.fromisoformat(n["publicado_em"]).astimezone(fuso)
        itens.append({**n, "hora": local.strftime("%H:%M"), "dia": local.date()})
    itens.sort(key=lambda n: n["publicado_em"], reverse=True)

    dias = [
        {"titulo": data_por_extenso(dia), "noticias": list(grupo)}
        for dia, grupo in groupby(itens, key=lambda n: n["dia"])
    ]
    fontes = sorted({n["fonte"] for n in itens})
    agora = datetime.now(fuso).strftime("%d/%m/%Y às %H:%M")

    pendentes = [
        {**n, "texto_post": montar_texto(n, config["x"]["incluir_link"])}
        for n in itens if n["status_x"] in ("pendente", "erro")
    ]
    for p in pendentes:
        p["tamanho"] = tamanho_no_x(p["texto_post"])

    PASTA_SITE.mkdir(exist_ok=True)
    comum = {"site": config["site"], "atualizado_em": agora, "fontes": fontes}

    (PASTA_SITE / "index.html").write_text(
        ambiente.get_template("index.html").render(dias=dias, total=len(itens), **comum),
        encoding="utf-8",
    )
    (PASTA_SITE / "revisao.html").write_text(
        ambiente.get_template("revisao.html").render(
            pendentes=pendentes, modo_x=config["x"]["modo"], **comum
        ),
        encoding="utf-8",
    )
    shutil.copy(PASTA_TEMPLATES / "estilo.css", PASTA_SITE / "estilo.css")
    # Arquivo vazio que avisa ao GitHub Pages para publicar os arquivos como estão.
    (PASTA_SITE / ".nojekyll").touch()
