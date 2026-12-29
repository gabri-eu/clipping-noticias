# Clipping de Notícias (site + perfil no X)

Robô que, de hora em hora:

1. lê os feeds RSS dos principais portais de notícias;
2. guarda só as notícias novas (sem repetir);
3. pede a uma IA (Claude, da Anthropic) um resumo curto, com palavras próprias;
4. atualiza um site com **título, portal, horário e resumo**, com link para a matéria original;
5. posta no X (Twitter) **título + portal + resumo**, só depois da sua aprovação (ou sozinho, se você quiser).

Tudo roda de graça no GitHub (Actions + Pages). O que custa dinheiro é a IA e a API do X. Veja a seção **Quanto custa por mês** no fim.

---

## Sumário

1. [Estrutura dos arquivos](#1-estrutura-dos-arquivos)
2. [O que você precisa ter](#2-o-que-você-precisa-ter)
3. [Rodar no seu computador (sem gastar nada)](#3-rodar-no-seu-computador-sem-gastar-nada)
4. [Ligar o resumo com IA](#4-ligar-o-resumo-com-ia)
5. [Ligar a postagem no X](#5-ligar-a-postagem-no-x)
6. [Colocar no ar no GitHub (roda sozinho de hora em hora)](#6-colocar-no-ar-no-github)
7. [Aprovar posts pelo celular](#7-aprovar-posts-pelo-celular)
8. [Configurações (config.toml)](#8-configurações-configtoml)
9. [Quanto custa por mês](#9-quanto-custa-por-mês)
10. [Problemas comuns](#10-problemas-comuns)
11. [Cuidados com direitos autorais e com o X](#11-cuidados-com-direitos-autorais-e-com-o-x)

---

## 1. Estrutura dos arquivos

```
clipping-noticias/
├── main.py                  comandos: rodar, verificar, pendentes, aprovar, site
├── config.toml              fontes, modo do X, limites (é aqui que você mexe)
├── requirements.txt         bibliotecas Python necessárias
├── .env.exemplo             modelo do arquivo de chaves (uso local)
├── .gitignore               impede que o .env e o site gerado subam para o GitHub
├── clipping/
│   ├── configuracao.py      lê config.toml e .env
│   ├── coleta.py            baixa e lê os feeds RSS
│   ├── banco.py             guarda as notícias em dados/noticias.json
│   ├── resumo.py            resumo com a API do Claude
│   ├── postagem_x.py        monta e publica o post no X
│   └── site.py              gera o site estático
├── templates/               HTML e CSS do site
├── dados/
│   ├── noticias.json        notícias dos últimos dias (gerado sozinho)
│   └── aprovados.txt        IDs dos posts que você aprovou
└── .github/workflows/
    └── clipping.yml         agenda a execução de hora em hora no GitHub
```

A pasta `site/` aparece quando você roda o programa. Ela tem `index.html` (o clipping) e `revisao.html` (os posts esperando aprovação).

---

## 2. O que você precisa ter

| Item | Para quê | Custo |
|---|---|---|
| Python 3.11 ou mais novo | rodar o programa no seu computador | grátis |
| Git (opcional, mas ajuda) | enviar os arquivos para o GitHub | grátis |
| Conta no GitHub | rodar de hora em hora e hospedar o site | grátis (repositório público) |
| Conta na Anthropic (platform.claude.com) | resumos com IA | pago por uso |
| Conta de desenvolvedor no X (console.x.com) | postar no perfil | pago por uso |

Dá para começar só com as três primeiras linhas: o site funciona sem IA (só com as chamadas) e sem X.

---

## 3. Rodar no seu computador (sem gastar nada)

### 3.1 Abrir o terminal na pasta do projeto

- **Windows:** abra a pasta `clipping-noticias` no Explorador, clique na barra de endereço, digite `powershell` e aperte Enter.
- **Mac/Linux:** abra o Terminal e use `cd` até a pasta.

### 3.2 Criar o ambiente virtual e instalar as bibliotecas

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Mac/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Se o Windows recusar o `Activate.ps1` com erro de "execution policy", rode uma vez `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, responda `S` e tente de novo.

Depois de ativado, o terminal mostra `(.venv)` no começo da linha. Sempre que abrir um terminal novo, ative de novo (só a segunda linha).

### 3.3 Testar os feeds

```bash
python main.py verificar
```

Cada portal aparece como `OK` ou `FALHA`. Um portal com `FALHA` não atrapalha os outros. Para desligá-lo, abra `config.toml` e troque `ativa = true` por `ativa = false` na fonte dele.

### 3.4 Primeira execução, sem IA e sem X

```bash
python main.py rodar --sem-ia --simular
```

- `--sem-ia`: não chama a API do Claude (custo zero, o site mostra só as chamadas).
- `--simular`: mostra na tela como ficariam os posts do X, sem enviar nada.

Abra o arquivo `site/index.html` no navegador (clique duas vezes nele) para ver o clipping.

Rode o mesmo comando de novo: a linha `Coleta:` deve mostrar 0 ou poucas notícias novas, porque as repetidas são ignoradas.

---

## 4. Ligar o resumo com IA

### 4.1 Criar a conta e a chave

1. Entre em platform.claude.com e crie a conta (é diferente da conta do claude.ai).
2. Em **Billing**, compre créditos (a API é pré-paga).
3. Em **Limits**, defina um limite de gasto mensal. Sugestão para começar: US$ 10.
4. Em **API Keys**, clique em **Create Key**, dê um nome (ex.: `clipping`) e copie a chave. Ela só aparece uma vez.

Para testar só no seu computador, você também pode entrar sem chave, pela ferramenta de linha de comando da Anthropic:

```bash
ant auth login   # ou defina ANTHROPIC_API_KEY. ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart
```

Para o GitHub (seção 6) a chave é obrigatória.

### 4.2 Colocar a chave no arquivo .env

1. Copie o arquivo `.env.exemplo` e renomeie a cópia para `.env`.
2. Abra o `.env` no VS Code e cole a chave depois de `ANTHROPIC_API_KEY=` (sem espaços, sem aspas).
3. Salve.

O `.env` nunca vai para o GitHub (o `.gitignore` já bloqueia).

### 4.3 Testar

```bash
python main.py rodar --simular
```

Agora o site mostra o resumo embaixo de cada título. Se aparecer `AVISO: IA: ...`, veja a seção 10.

O modelo usado é o `claude-haiku-5-5`, o mais barato. Para trocar, mude `modelo` em `config.toml` (veja o custo na seção 9 antes).

---

## 5. Ligar a postagem no X

### 5.1 Criar o app no X

Faça isto **logado no perfil que vai publicar o clipping**, porque os posts saem da conta que gerar os tokens.

1. Entre em console.x.com e crie a conta de desenvolvedor.
2. Crie um **App**.
3. Nas configurações de autenticação do app (**User authentication settings**), escolha a permissão **Read and write**. Se pedir uma URL de retorno e um site, pode usar o endereço do seu site no GitHub.
4. Em **Keys and tokens**, gere:
   - **API Key** e **API Key Secret** (às vezes chamados de *Consumer Keys*);
   - **Access Token** e **Access Token Secret**. Gere estes **depois** de mudar a permissão para Read and write. Se gerou antes, gere de novo.
5. Em **Billing**, compre créditos e defina um **limite de gasto** por ciclo. Sugestão para começar: US$ 10.

Os nomes dos menus podem mudar um pouco; a ideia é sempre a mesma: um par de chaves do app e um par de tokens do usuário.

### 5.2 Colocar as chaves no .env

No mesmo arquivo `.env`, preencha:

```
X_API_KEY=...
X_API_SECRET=...
X_ACCESS_TOKEN=...
X_ACCESS_TOKEN_SECRET=...
```

### 5.3 Testar com aprovação manual (recomendado)

O `config.toml` já vem com `modo = "aprovacao"`. Então nada é postado sem você aprovar.

```bash
python main.py rodar --simular     # coleta e gera o site
python main.py pendentes           # lista os posts esperando aprovação, com o ID de cada um
python main.py aprovar 26b9b0a89d  # troque pelo ID que você escolheu (pode passar vários)
python main.py rodar               # agora sim posta os aprovados
```

Confira o post no perfil. Cada post sem link custa US$ 0,015.

---

## 6. Colocar no ar no GitHub

Aqui o programa passa a rodar sozinho, de hora em hora, e o site fica público.

### 6.1 Criar o repositório

1. No GitHub, clique em **New repository**.
2. Nome: `clipping-noticias`. Marque **Public** (o GitHub Pages grátis exige repositório público; as chaves continuam secretas).
3. Crie sem README (o projeto já tem um).

### 6.2 Enviar os arquivos

Com Git, dentro da pasta do projeto (troque `SEU-USUARIO`):

```bash
git init
git add .
git commit -m "Primeira versão do clipping"
git branch -M main
git remote add origin https://github.com/SEU-USUARIO/clipping-noticias.git
git push -u origin main
```

Antes do `git commit`, rode `git status` e confira que **`.env` não aparece** na lista.

Sem Git: na página do repositório, use **Add file > Upload files** e arraste todos os arquivos e pastas, **menos** `.env`, `.venv` e `site`. A pasta `.github` é escondida no Windows: ative "Itens ocultos" no Explorador para enxergá-la.

### 6.3 Cadastrar as chaves como Secrets

No repositório: **Settings > Secrets and variables > Actions > New repository secret**. Crie um por um, com estes nomes exatos:

| Nome | Valor |
|---|---|
| `ANTHROPIC_API_KEY` | chave da Anthropic |
| `X_API_KEY` | API Key do X |
| `X_API_SECRET` | API Key Secret do X |
| `X_ACCESS_TOKEN` | Access Token do X |
| `X_ACCESS_TOKEN_SECRET` | Access Token Secret do X |

Se faltar algum segredo do X, o site continua funcionando e nada é postado.

### 6.4 Ligar o site

1. **Settings > Pages**.
2. Em **Source**, escolha **GitHub Actions**.

### 6.5 Rodar a primeira vez

1. Aba **Actions**. Se pedir, clique para habilitar os workflows.
2. Clique em **Clipping de notícias** > **Run workflow** > **Run workflow**.
3. Espere ficar verde (1 a 2 minutos). O endereço do site aparece no resumo da execução, algo como `https://SEU-USUARIO.github.io/clipping-noticias/`.
4. Copie esse endereço para `url_base` em `config.toml`.

Daí em diante ele roda sozinho a cada hora (no minuto 7). O GitHub às vezes atrasa execuções agendadas em alguns minutos; isso é normal.

---

## 7. Aprovar posts pelo celular

1. Abra `https://SEU-USUARIO.github.io/clipping-noticias/revisao.html`. A página mostra cada post exatamente como vai sair, com o ID.
2. No GitHub (app ou navegador), abra `dados/aprovados.txt`, clique no lápis (editar), cole um ID por linha e clique em **Commit changes**.
3. Salvar esse arquivo dispara uma execução: os aprovados são postados em 1 ou 2 minutos.

A página de revisão é pública, mas não aparece em buscadores. Ela só mostra notícias que já estão no site.

Quando estiver confiante, você pode trocar para `modo = "automatico"` (seção 8).

---

## 8. Configurações (config.toml)

Edite pelo VS Code ou direto no GitHub. Os principais ajustes:

| Opção | O que faz |
|---|---|
| `[x] modo` | `"desligado"` (só site), `"aprovacao"` (posta o que você aprovar) ou `"automatico"` (posta sozinho as mais recentes) |
| `[x] incluir_link` | `false` = post sem link, US$ 0,015. `true` = post com link, US$ 0,20 (13 vezes mais caro) |
| `[x] max_posts_por_execucao` | teto de posts por hora |
| `[x] max_posts_por_dia` | teto de posts por dia (controla o gasto) |
| `[ia] usar_resumo` | `false` = só a chamada, sem IA (custo zero) |
| `[ia] modelo` | modelo da Anthropic |
| `[geral] dias_guardados` | quantos dias de notícias ficam no site |
| `[[fontes]]` | lista de portais; copie um bloco para adicionar outro feed |

No modo `automatico`, a cada hora ele posta as notícias mais recentes até o teto, e ignora as outras daquela hora.

**Sobre as fontes:** daqui eu só consegui confirmar que os feeds da **Agência Brasil** e do **Metrópoles** estavam funcionando (29/12/2026). Os outros são endereços conhecidos que eu não consegui acessar deste ambiente. Rode `python main.py verificar` no seu computador logo no início.

---

## 9. Quanto custa por mês

Valores em dólar, conferidos em 29/12/2026. O cartão internacional ainda cobra IOF.

### Hospedagem e agendamento

| Item | Custo |
|---|---|
| GitHub Actions (repositório público) | grátis |
| GitHub Pages (site) | grátis |
| Domínio próprio (opcional, ex.: `.com.br`) | pago por ano, no registro.br |

### Resumos com IA (Anthropic)

Preço do `claude-haiku-5-5`: US$ 0,10 por milhão de tokens de entrada e US$ 0,50 por milhão de saída.

Cada resumo usa por volta de 350 tokens de entrada e 150 de saída, ou seja, cerca de **US$ 0,0001 por notícia** (um centésimo de centavo de dólar).

| Volume | Notícias por mês | Custo |
|---|---|---|
| 7 portais, ~40 notícias novas por hora | ~30 mil | **~US$ 3** |
| teto do config (15 por portal por hora) | ~75 mil | ~US$ 8 |

Se trocar para o `claude-opus-5-6` (melhor redação), o custo sobe uns 40 vezes: perto de US$ 130 por mês no mesmo volume. Os números são estimativas; o consumo real aparece na página **Usage** do console da Anthropic.

### Posts no X

Preço por post (docs.x.com): **US$ 0,015 sem link** e **US$ 0,20 com link**. Não há mensalidade nem mínimo. Os créditos são comprados antes, no console do X. O X informa um bônus de US$ 20 em créditos para quem faz a primeira compra.

| Posts por dia | Por mês | Sem link | Com link |
|---|---|---|---|
| 10 | 300 | US$ 4,50 | US$ 60 |
| 24 (padrão do config) | 720 | **US$ 10,80** | US$ 144 |
| 48 | 1.440 | US$ 21,60 | US$ 288 |

### Resumo

| Cenário | Custo mensal aproximado |
|---|---|
| Só o site, sem IA e sem X | US$ 0 |
| Site com resumos de IA, sem X | ~US$ 3 a 8 |
| Site + IA + 24 posts por dia sem link | **~US$ 14 a 19** |
| Site + IA + 24 posts por dia com link | ~US$ 147 a 152 |

Para nunca ter surpresa, configure limite de gasto nos dois consoles (Anthropic e X).

---

## 10. Problemas comuns

| Mensagem | O que fazer |
|---|---|
| `FALHA <portal>: 403` ou `404` | o portal bloqueou ou mudou o feed. Desligue a fonte ou procure o novo endereço de RSS no site do portal |
| `AVISO: IA: nenhuma credencial` | o `.env` não tem `ANTHROPIC_API_KEY` (local) ou falta o Secret (GitHub) |
| `AVISO: IA: chave da Anthropic inválida` | gere outra chave e atualize o `.env` ou o Secret |
| `AVISO: IA (...): erro 400` ou `402` | geralmente falta de crédito na Anthropic |
| `AVISO: X: segredos da API do X não configurados` | faltam os quatro segredos do X |
| `X respondeu 401` | chaves erradas, ou tokens gerados antes de mudar para Read and write |
| `X respondeu 402` ou `403` | sem créditos, limite de gasto atingido ou permissão errada |
| `X respondeu 429` | muitos posts em pouco tempo; diminua os tetos |
| Workflow vermelho no passo "Salvar os dados" | alguém editou `dados/` ao mesmo tempo; a próxima execução resolve |
| Execuções agendadas pararam | o GitHub pode pausar agendamentos de repositórios parados há muito tempo; ele avisa por e-mail. Reative em **Actions** |

---

## 11. Cuidados com direitos autorais e com o X

- O site e os posts usam o **título** da matéria, o **nome do portal** e um **resumo escrito pela IA** com palavras próprias, sempre com link para o original no site. O texto dos portais é usado só para gerar o resumo e é apagado em seguida.
- Cada portal tem seus termos de uso para os feeds. Se o projeto tiver fins comerciais, vale ler os termos dos portais escolhidos.
- O X tem regras para contas automatizadas. Nas configurações da conta do clipping, marque-a como automatizada, informando a conta responsável.
- Revise os resumos nas primeiras semanas (modo `aprovacao`): IA pode errar, e o perfil assina o que publica.
