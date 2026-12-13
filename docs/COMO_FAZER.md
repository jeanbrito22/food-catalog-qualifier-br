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

Linha contínua é o que já roda: o download do Open Food Facts para Parquet, o staging que o lê via `source()` e o
gerador, que a partir desse Parquet cria o `store_items.parquet`.
O restante é o plano: os itens das lojas entram no dbt como source, a silver limpa e deduplica, a gold liga cada item
ao produto canônico, e o agente consulta só as métricas do MetricFlow. A seta "avaliação do match" mostra que o
`store_items_truth.parquet`, criado pelo gerador, serve só para medir a precisão do mapeamento.

## Etapa 1 — Dados de entrada

### Caminho curto: reproduzir os mesmos dados

Não baixa nada e não chama o LLM. Pré-requisito: o ambiente da Etapa 0. Na raiz, em PowerShell:

```powershell
New-Item -ItemType Directory -Force data\raw | Out-Null             # cria data/raw se não existir
Copy-Item data\seeds\off_brasil.parquet data\raw\off_brasil.parquet   # restaura o catálogo de referência
python scripts/generate_store_items.py                                # gera os itens das lojas e o gabarito
```

**Saída esperada:** 10 lojas, `Itens distintos: 1368 | linhas com duplicados: 1395`, EAN ausente 30,0% e EAN errado 3,1%.

As seções abaixo explicam como os arquivos versionados foram criados.

### Baixar a amostra do Open Food Facts

Atenção: um novo download pode trazer outros produtos (a base muda e o `LIMIT` não tem ordem).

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

### Conferir o gabarito e congelar a cópia

Para escolher o critério dos produtos base, contamos quantos têm todos os campos:

```powershell
@'
import duckdb
duckdb.sql("""
    select
        count(*) as total,
        count(*) filter (where len(product_name) > 0 and brands <> '' and quantity <> ''
                         and regexp_full_match(code, '[0-9]{13}')) as completos
    from 'data/raw/off_brasil.parquet'
""").show()
'@ | python -
Copy-Item data\raw\off_brasil.parquet data\seeds\off_brasil.parquet   # só ao trocar a amostra de propósito
```

**Saída esperada:** `total` 2000 e `completos` 1365.

### Instalar o Claude Code no terminal (só para gerar os nomes de novo)

```powershell
irm https://claude.ai/install.ps1 | iex          # instalador oficial
$pasta = "$env:USERPROFILE\.local\bin"
$atual = [Environment]::GetEnvironmentVariable("Path", "User")
[Environment]::SetEnvironmentVariable("Path", "$atual;$pasta", "User")   # rode uma vez só
```

Feche e abra o VS Code, rode `claude` para fazer o login e teste:

```powershell
claude -p "Responda apenas: ok" --model haiku    # deve responder ok
```

Se houver uma variável `ANTHROPIC_API_KEY`, o `claude` pode cobrar pela API em vez de usar a assinatura.

### Gerar os nomes das lojas com o LLM

Só é necessário se mudar os produtos ou o sortimento: o resultado já está em `data/seeds/store_llm_names.jsonl`.
O script pede apenas os pares produto + loja que ainda não estão no arquivo.

```powershell
python scripts/generate_llm_names.py --test    # 3 produtos, mostra na tela e não grava
python scripts/generate_llm_names.py           # gera o que falta (do zero: 10 chamadas)
```

**Saída esperada:** `Lote 1/10: ... itens salvos` até `10/10`. Sem nada faltando: `Chamadas a fazer: 0`.
O texto muda a cada geração, então o arquivo gerado do zero não será igual ao versionado.

### Como o gerador funciona

| Arquivo | Lê | Grava |
|---|---|---|
| `scripts/config/store_items.yml` | (configuração: semente, tamanhos, proporções) | |
| `scripts/prompts/store_names.md` | (instruções ao Claude) | |
| `scripts/generate_llm_names.py` | catálogo, configuração e prompt | `data/seeds/store_llm_names.jsonl` |
| `scripts/generate_store_items.py` | `.jsonl` e configuração | `data/raw/store_items.parquet` e `store_items_truth.parquet` |

O `store_items_truth.parquet` é a resposta certa: só a avaliação do match pode lê-lo.
Para testar uma proporção, mude o `.yml` e rode só o `generate_store_items.py`.

**Erros comuns:**
- `Comando 'claude' não encontrado`: veja a instalação acima.
- `Lote N falhou duas vezes`: rode de novo; os lotes já salvos são mantidos.
- `Falta data/seeds/store_llm_names.jsonl`: restaure o arquivo com `git checkout -- data/seeds`.
- `No files found` para `off_brasil.parquet`: restaure a cópia (caminho curto acima).
- Acentos estranhos no terminal do Windows: rode `$env:PYTHONUTF8 = "1"` antes do script.
