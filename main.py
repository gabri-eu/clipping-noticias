"""Ponto de entrada do clipping. Exemplos de uso (no terminal, dentro da pasta do projeto):

  python main.py rodar              coleta, resume, posta (conforme o modo) e gera o site
  python main.py rodar --simular    igual, mas só MOSTRA os posts do X, sem enviar
  python main.py rodar --sem-ia     não chama a IA (só as chamadas, custo zero)
  python main.py verificar          testa quais feeds RSS estão respondendo
  python main.py pendentes          lista os posts esperando aprovação
  python main.py aprovar ID1 ID2    aprova posts para a próxima execução
  python main.py site               só gera o site de novo
"""

import argparse
import sys
from zoneinfo import ZoneInfo

from clipping import banco
from clipping.coleta import coletar_fonte, coletar_todas
from clipping.configuracao import PASTA_PROJETO, carregar_config
from clipping.postagem_x import escolher_para_postar, montar_texto, postar
from clipping.resumo import resumir_todas
from clipping.site import PASTA_SITE, gerar_site

ARQUIVO_APROVADOS = PASTA_PROJETO / "dados" / "aprovados.txt"


def ler_aprovados() -> list[str]:
    if not ARQUIVO_APROVADOS.exists():
        return []
    linhas = ARQUIVO_APROVADOS.read_text(encoding="utf-8").splitlines()
    return [l.strip() for l in linhas if l.strip() and not l.strip().startswith("#")]


def gravar_aprovados(ids: list[str]) -> None:
    cabecalho = "# Coloque aqui um ID por linha (veja a página revisao.html do site).\n"
    ARQUIVO_APROVADOS.write_text(cabecalho + "".join(f"{i}\n" for i in ids), encoding="utf-8")


def comando_rodar(config: dict, simular: bool, sem_ia: bool) -> int:
    fuso = ZoneInfo(config["geral"]["fuso_horario"])
    noticias = banco.carregar()

    novas, erros = coletar_todas(config, noticias)
    print(f"Coleta: {len(novas)} notícias novas.")

    if sem_ia:
        config["ia"]["usar_resumo"] = False
    erros += resumir_todas(novas, config)
    for n in novas:
        n.pop("descricao_rss", None)  # não guardamos o texto dos portais
        noticias[n["id"]] = n

    aprovados = ler_aprovados()
    escolhidas = escolher_para_postar(noticias, novas, aprovados, config, fuso)
    erros += postar(escolhidas, config, simular)
    postadas = sum(1 for n in escolhidas if n["status_x"] == "postado")
    print(f"X: modo {config['x']['modo']}, {postadas} post(s) enviados"
          + (" (simulação)" if simular else "") + ".")

    # Aprovados que ainda não foram postados (por limite ou erro) ficam para a próxima.
    gravar_aprovados([
        i for i in aprovados
        if i in noticias and noticias[i]["status_x"] in ("pendente", "erro")
    ])

    removidas = banco.remover_antigas(noticias, config["geral"]["dias_guardados"])
    if removidas:
        print(f"Limpeza: {removidas} notícias antigas removidas.")

    banco.salvar(noticias)
    gerar_site(noticias, config, fuso)
    print(f"Site gerado em {PASTA_SITE / 'index.html'}")

    for erro in erros:
        print(f"AVISO: {erro}", file=sys.stderr)
    return 0


def comando_verificar(config: dict) -> int:
    geral = config["geral"]
    for fonte in config["fontes"]:
        estado = "" if fonte.get("ativa", True) else " (desativada)"
        try:
            itens = coletar_fonte(fonte, 50, geral["timeout_segundos"])
            com_trecho = sum(1 for i in itens if i["descricao_rss"])
            print(f"OK    {fonte['nome']}{estado}: {len(itens)} itens, {com_trecho} com trecho para resumo")
        except Exception as erro:
            print(f"FALHA {fonte['nome']}{estado}: {erro}")
    return 0


def comando_pendentes(config: dict) -> int:
    noticias = banco.carregar()
    pendentes = [n for n in noticias.values() if n["status_x"] in ("pendente", "erro")]
    pendentes.sort(key=lambda n: n["publicado_em"], reverse=True)
    if not pendentes:
        print("Nenhum post esperando aprovação.")
    for n in pendentes:
        print(f"\nID {n['id']}  [{n['fonte']}]")
        print(montar_texto(n, config["x"]["incluir_link"]))
    return 0


def comando_aprovar(ids: list[str]) -> int:
    noticias = banco.carregar()
    atuais = ler_aprovados()
    for id_ in ids:
        if id_ not in noticias:
            print(f"ID {id_} não encontrado (confira em 'python main.py pendentes').")
        elif id_ not in atuais:
            atuais.append(id_)
            print(f"ID {id_} aprovado: {noticias[id_]['titulo']}")
    gravar_aprovados(atuais)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Clipping de notícias")
    sub = parser.add_subparsers(dest="comando", required=True)
    rodar = sub.add_parser("rodar", help="executa o clipping completo")
    rodar.add_argument("--simular", action="store_true", help="não envia nada ao X")
    rodar.add_argument("--sem-ia", action="store_true", help="não chama a API do Claude")
    sub.add_parser("verificar", help="testa os feeds RSS")
    sub.add_parser("pendentes", help="lista posts esperando aprovação")
    aprovar = sub.add_parser("aprovar", help="aprova posts pelo ID")
    aprovar.add_argument("ids", nargs="+")
    sub.add_parser("site", help="só gera o site")
    args = parser.parse_args()

    config = carregar_config()
    if args.comando == "rodar":
        return comando_rodar(config, args.simular, args.sem_ia)
    if args.comando == "verificar":
        return comando_verificar(config)
    if args.comando == "pendentes":
        return comando_pendentes(config)
    if args.comando == "aprovar":
        return comando_aprovar(args.ids)
    if args.comando == "site":
        gerar_site(banco.carregar(), config, ZoneInfo(config["geral"]["fuso_horario"]))
        print(f"Site gerado em {PASTA_SITE / 'index.html'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
