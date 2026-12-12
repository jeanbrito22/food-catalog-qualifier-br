# Como fazer (passo a passo reproduzível)

Este arquivo deve permitir refazer o projeto do zero **sem ajuda de IA**.
Cada etapa do roadmap ganha uma seção com: pré-requisitos, comandos na ordem, saída esperada e erros comuns.

## Etapa 0 — Fundação

### Ambiente Python

**Pré-requisitos:** Python 3.11 ou mais novo e Git. Comandos em PowerShell, na raiz do repositório.

```powershell
python -m venv .venv                          # cria o ambiente virtual (pule se a pasta já existir)
.venv\Scripts\activate                        # ativa; o prompt passa a mostrar (.venv)
python -m pip install -r requirements.txt     # instala as dependências do projeto
python -m pip check                           # confere conflitos
dbt --version                                 # confere o dbt e o adaptador
```

No Git Bash, a ativação é `source .venv/Scripts/activate`.

**Saída esperada:** `No broken requirements found.` e, no `dbt --version`, `dbt-core` 1.x com o plugin `duckdb`.

**Erros comuns:**
- `a execução de scripts foi desabilitada` ao ativar: rode `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.
- `dbt` não reconhecido: o ambiente virtual não está ativado.
- Aviso de que existe o dbt v2: pode ignorar, o projeto usa o dbt Core v1 (faixa no `requirements.txt`).

### Projeto dbt

Pré-requisito: o ambiente Python acima, com o `.venv` ativado. Os comandos do dbt rodam **de dentro de `catalog/`**,
porque é lá que o dbt procura o `profiles.yml` e onde fica o banco `catalog.duckdb`.

```powershell
dbt init food_catalog --skip-profile-setup   # na raiz: gera o esqueleto (depois, renomeie a pasta para catalog/)
cd catalog
dbt debug                                     # confere o projeto e a conexão
```

Crie `catalog/profiles.yml` (o `dbt_project.yml` diz **o que** o projeto é, e o `profiles.yml` diz **onde** ele roda):

```yaml
food_catalog:
  target: dev
  outputs:
    dev:
      type: duckdb
      path: catalog.duckdb
      threads: 4
```

**Saída esperada:** `All checks passed!`.

**Erros comuns:**
- `Could not find profile named 'food_catalog'`: você rodou o dbt fora de `catalog/`.
- Indentação do YAML com tab: use sempre espaços.

No `dbt_project.yml`, cada pasta de `models/` recebe a materialização e a tag da sua camada
(`staging` e `intermediate` = view + tag `silver`; `marts` = table + tag `gold`).
`dbt ls --select tag:silver` lista o que pertence à camada.

### Hook de commit automático

O `.claude/hooks/auto-commit.sh` cria um commit local quando o Claude Code termina uma resposta com arquivos alterados.

```bash
git log --oneline -5      # procure por "chore(checkpoint): alterações automáticas"
git show --stat <hash>    # mostra quais arquivos entraram no commit
```

**Erros comuns:**
- O commit não aparece: abra o Claude Code na raiz deste repositório, e não em outra pasta.
- Erro de `\r` ao rodar o script no Windows: ele precisa de fim de linha LF.

### Diagrama de arquitetura

1. No VS Code, instale a extensão "Draw.io Integration" (Henning Dieterichs).
2. Abra `docs/diagrams/arquitetura.drawio.svg` (para começar do zero, crie um arquivo vazio com esse nome).
3. Desenhe da esquerda para a direita, uma caixa por componente, com o nome real do modelo.
4. Cores: bronze `#CD7F32`, silver `#C0C0C0`, gold `#FFD700`, semântica `#6C8EBF`, agente `#82B366`, fontes `#F5F5F5`.
5. O que ainda não existe fica tracejado (painel de estilo → linha tracejada). Salve.

![Arquitetura](diagrams/arquitetura.drawio.svg)

Linha contínua é o que já roda: o download do Open Food Facts para Parquet e o staging que o lê via `source()`.
O restante é o plano: os itens das lojas entram pela bronze, a silver limpa e deduplica, a gold liga cada item
ao produto canônico, e o agente consulta só as métricas do MetricFlow. A seta "avaliação do match" mostra que o gabarito também serve para medir a precisão do mapeamento.

## Etapa 1 — Dados de entrada

### Baixar a amostra do Open Food Facts

O script lê o Parquet do Hugging Face com DuckDB, filtra o Brasil na consulta e salva em `data/raw/` (fora do Git).

1. Crie um token de **leitura** em huggingface.co/settings/tokens.
2. Copie `.env.example` para `.env` e preencha `HF_TOKEN=` com o token. O `.env` nunca vai para o Git.
3. Rode, na raiz, com o `.venv` ativado:

```powershell
python scripts/baixar_off_brasil.py --describe   # só mostra as colunas do dataset
python scripts/baixar_off_brasil.py              # baixa até 2000 produtos para data/raw/off_brasil.parquet
```

**Saída esperada:** `Autenticado no Hugging Face com HF_TOKEN.` e `2000 produtos (2000 códigos distintos) salvos em ...`.
A execução pode levar vários minutos, porque o arquivo é lido remotamente.

**Erros comuns:**
- `HTTP 429 Too Many Requests`: limite de leituras anônimas do Hugging Face. Configure o `HF_TOKEN`.
- `Aviso: HF_TOKEN não definido`: o `.env` não está na raiz ou a variável está vazia.

### Source e staging no dbt

O Parquet entra no dbt só como **source** (`catalog/models/staging/sources.yml`), usando o `external_location` do `dbt-duckdb`:
o arquivo é lido direto, sem cópia para o banco. O caminho `../data/raw/...` é relativo a `catalog/`.

O modelo `stg_open_food_facts__produtos` só renomeia colunas, acerta tipos e escolhe o idioma do nome (português, ou o idioma
principal se não houver). A coluna `product_name_lang` registra de onde veio o nome. Nome de modelo de staging: `stg_<source>__<entidade>`.

```powershell
cd catalog
dbt build      # cria a view e roda os testes (not_null e unique em code, accepted_values em product_name_lang)
```

**Saída esperada:** `Done. PASS=4 WARN=0 ERROR=0`. O aviso sobre `intermediate` e `marts` sem uso é normal enquanto as pastas estão vazias.

Antes de testar unicidade, confira se há duplicados (a amostra de 2000 não tem):

```sql
select code, count(*) from 'data/raw/off_brasil.parquet' group by code having count(*) > 1;
```

**Erros comuns:**
- `False is not of type 'string'` no `sources.yml`: o YAML leu o nome `off` como o booleano `false`. Evite `off`, `on`, `yes` e `no` como nomes.
- `No files found` na source: o dbt foi rodado fora de `catalog/`, e o caminho relativo não bate.
