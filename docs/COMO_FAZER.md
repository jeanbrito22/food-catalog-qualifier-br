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

#### Quando rodar `scripts/render_diagram.py`

**Em todo fechamento de etapa**, depois de atualizar as caixas e antes do commit. Na raiz do repositório,
com o ambiente virtual ativado:

```bash
python scripts/render_diagram.py
```

- `python scripts/render_diagram.py` roda o script sobre `docs/diagrams/arquitetura.drawio.svg`. Para outro
  diagrama, passe o caminho como argumento.
- Saída esperada: `arquitetura.drawio.svg: imagem redesenhada`. Depois, `git diff --stat` mostra se algo mudou.
- Para que serve: o arquivo guarda o XML editável e a imagem. Se você mudar só o XML (num editor de texto),
  o GitHub continua mostrando a imagem antiga até o script rodar.
- Ele **não** atualiza o conteúdo: caixas e setas novas você desenha no passo anterior.
- Ele redesenha num estilo simples (retângulos, setas e rótulos) e substitui o desenho feito pelo draw.io.
  Outras formas, como losangos ou ícones, sairiam como retângulos.

**Erros comuns:**
- `KeyError: 'content'`: o arquivo foi salvo sem a cópia do diagrama. No draw.io, exporte como SVG marcando
  "Incluir cópia do diagrama".

![Arquitetura](diagrams/arquitetura.drawio.svg)

Linha contínua é o que já roda: da ingestão até a gold (match, mapeamento versionado e fato), mais os scripts
de embeddings, calibração e avaliação. Tracejado é o plano: métricas e agente. O `experimento_vss.py` fica fora
do desenho por não fazer parte do fluxo.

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

## Etapa 2 — Bronze e staging

Pré-requisitos: o ambiente da Etapa 0 (rode `python -m pip install -r requirements.txt` de novo, para instalar a
Data Contract CLI) e os arquivos da Etapa 1 em `data/raw/`. Comandos em PowerShell, com o `.venv` ativado.

A ordem é: **contrato → build → freshness**. O contrato confere o arquivo antes de o dbt ler.

### 1. Validar o data contract (na raiz)

```powershell
$env:PYTHONUTF8 = "1"                                      # evita erro de acento no terminal do Windows
datacontract test contracts/store_items.odcs.yaml
echo $LASTEXITCODE                                         # 0 = aprovado, 1 = reprovado
```

**Saída esperada:** todas as checagens `passed`, menos 8 `warning` de tipo em Parquet, e código de saída 0.
O porquê dos avisos está no [ADR 0004](adr/0004-data-contract-na-entrada.md).

Para ver o contrato reprovar, copie-o para uma pasta temporária, troque o caminho do Parquet (**nos dois lugares**)
por um arquivo com erro e rode `datacontract test` na cópia. Um arquivo com o EAN como número se cria assim:

```powershell
python -c "import duckdb; duckdb.sql('''copy (select 's1' store_id, 'i1' store_item_id, 'x' raw_name, 'x' raw_brand, '2L' raw_quantity, 123 raw_ean, 1.5::decimal(10,2) price, now()::timestamp updated_at) to 'ean_numero.parquet' (format parquet)''')"
```

### 2. Construir a silver (dentro de `catalog/`)

```powershell
cd catalog
dbt build --select tag:silver      # cria as views de staging e roda os testes
sqlfluff lint models/              # confere o estilo do SQL
```

**Saída esperada:** `Done. PASS=9 WARN=0 ERROR=0` e o lint terminando sem violações.

O `stg_lojas__itens` é um modelo só para as 10 lojas (elas chegam no mesmo arquivo). Ele não deduplica: por isso o
teste `unique` é sobre `store_id` + `store_item_id` + `updated_at`. O `store_items_truth.parquet` não tem source
de propósito.

### 3. Conferir o freshness (dentro de `catalog/`)

```powershell
dbt source freshness --select source:lojas
```

Compara o maior `updated_at` com a hora atual: avisa depois de 24h e falha depois de 48h. O `dbt build` **não** roda
essa checagem.

**Se der `ERROR STALE`**, os dados estão velhos, o que é esperado em dados gerados. Para renovar:

1. Em `scripts/config/store_items.yml`, ponha a data de hoje em `load_datetime` (ex.: `"2026-12-13T00:00:00"`).
2. Na raiz: `python scripts/generate_store_items.py` (não chama o LLM; com a mesma semente, só o `updated_at` muda).
3. Em `catalog/`: rode o `dbt source freshness` de novo. Esperado: `PASS` (ou `WARN` perto do fim do dia).

**Erros comuns:**
- `datacontract` não reconhecido: o `.venv` não está ativado ou faltou o `pip install`.
- `UnicodeEncodeError` no `datacontract`: faltou o `$env:PYTHONUTF8 = "1"`.
- `No files found` no contrato: ele roda da raiz. No dbt: ele roda de `catalog/`.
- `Conversion Error` no contrato: há um valor que não converte para o tipo declarado (ex.: `price` = "abc").
- `custom_sql(store_items) was N, expected = 0`: N colunas vieram com outro tipo. Para saber quais, rode em Python
  `duckdb.sql("describe select * from 'data/raw/store_items.parquet'").show()`.

## Kanban no GitHub (issues, milestones e Projects)

O `docs/ROADMAP.md` é a fonte: cada etapa vira um milestone e cada item vira uma issue.
Quadro: https://github.com/users/jeanbrito22/projects/1 (privado; as issues são públicas, como o repositório).

### Pré-requisitos (uma vez)
```bash
winget install --id GitHub.cli   # instala o gh; abra um terminal novo depois
gh auth login                    # entra na conta pelo navegador
gh auth refresh -s project       # permissão para mexer em Projects
```

### Criar o quadro (já feito; só para refazer do zero)
```bash
gh project create --owner @me --title "food-catalog-qualifier-br"   # anote o número do projeto
# aqui o dono precisa ser o login: com "@me" o link dá "different owner"
gh project link 1 --owner jeanbrito22 --repo jeanbrito22/food-catalog-qualifier-br
gh project field-list 1 --owner jeanbrito22 --format json          # anote o id do campo "Status"
```

Renomear as colunas. Faça com o quadro **vazio**: a mutação troca a lista de opções inteira.
```bash
gh api graphql -f query='
mutation {
  updateProjectV2Field(input: {
    fieldId: "<id do campo Status>",
    singleSelectOptions: [
      {name: "A fazer", color: GRAY,   description: ""},
      {name: "Fazendo", color: YELLOW, description: ""},
      {name: "Feito",   color: GREEN,  description: ""}
    ]
  }) { projectV2Field { ... on ProjectV2SingleSelectField { options { name } } } }
}'
```

Se o número do projeto mudar, ajuste `PROJECT` nos dois scripts de `scripts/github/`.
No site, para ver como quadro: abra o projeto, clique na seta ao lado do nome da visão e escolha **Layout: Board**.

### Os comandos por trás dos scripts
```bash
gh api 'repos/{owner}/{repo}/milestones' -f title="Etapa 0 — Fundação"       # não existe "gh milestone"
gh issue create --title "..." --milestone "Etapa 0 — Fundação" --body "..."
gh project item-add 1 --owner jeanbrito22 --url <url da issue>               # põe no quadro
gh issue close <número> --reason completed --comment "Concluído na tag etapa-0 (commit 84f14a7)."
```

### No dia a dia (na raiz do repositório, no Git Bash)
```bash
bash scripts/github/criar_backlog.sh             # espelha o ROADMAP; pode rodar de novo
gh issue list --milestone "Etapa 3 — Silver"     # números das issues da etapa
bash scripts/github/mover_issue.sh 14 "Fazendo"  # muda de coluna (troque 14 pelo número)
```
Esperado no `mover_issue.sh`: `Issue #14 -> Fazendo`. O backlog leva alguns minutos na primeira vez
(34 issues) e não imprime nada quando não há o que mudar.

**Erros comuns:**
- `gh: command not found`: terminal aberto antes da instalação. Abra outro (ou reinicie o VS Code).
- `your authentication token is missing required scopes [read:project]`: faltou o `gh auth refresh -s project`.
- Issue duplicada: o script reconhece pelo **título**. Se renomear um item no ROADMAP, renomeie a issue também
  (`gh issue edit <número> --title "..."`) antes de rodar.
- Issue fechada cedo demais: o item estava `[x]` antes do push. Reabra com `gh issue reopen <número>`.

**Mini-exercício:** crie uma issue avulsa (`gh issue create`), leve-a pelas três colunas com o `mover_issue.sh`
e feche com `gh issue close <número> --reason "not planned"`.

## Etapa 3 — Silver (camada intermediate)

**Pré-requisitos:** Etapa 2 concluída e `.venv` ativado. Comandos de dentro de `catalog/`.

### 1. Ordem do que foi construído
1. Macros em `catalog/macros/`: `normalize_text`, `parse_quantity_value` / `parse_quantity_unit`, `is_valid_gtin`.
2. `int_lojas__itens_deduplicados`: um envio por `store_id` + `store_item_id`, o de `updated_at` mais recente.
3. `int_lojas__itens` e `int_open_food_facts__produtos`: aplicam as macros dos dois lados.
4. Testes: genéricos e unit tests nos `.yml`, teste customizado em `catalog/tests/`.

### 2. Experimentar uma macro sem criar modelo
```bash
dbt show --inline "select {{ normalize_text(\"'PIRAQUÊ c/ Limão!'\") }} as txt"
dbt compile --select int_lojas__itens   # mostra o SQL que as macros geram
```
Esperado no primeiro: `piraque c limao`. O `dbt show` roda a consulta sem gravar nada.

### 3. Construir e testar
```bash
dbt build --select tag:silver          # modelos + data tests + unit tests
dbt test --select test_type:unit       # só os unit tests
sqlfluff lint models/ tests
```
Esperado: `ERROR=0` no dbt e `All Finished!` sem violações no lint.

### 4. Conferir o resultado
```bash
dbt show --inline "select ean_status, count(*) as n from {{ ref('int_lojas__itens') }} group by 1"
```
Com os dados atuais: `valid` 917, `missing` 410, `invalid` 41 (1.368 itens; 1.329 com quantidade lida).

**Erros comuns:**
- `Undefined jinja template variable` no `sqlfluff`: falta `load_macros_from_path = macros` no `catalog/.sqlfluff`.
- `unit_test` falha ao montar a entrada: a view de origem precisa existir; rode `dbt build`, não só `dbt test`.
- `Query produces an unknown number of result columns` (AM04): liste as colunas no `select` final.

### 5. Atualizar o diagrama
Abra `docs/diagrams/arquitetura.drawio.svg` no VS Code (extensão "Draw.io Integration") e edite as caixas.
Na Etapa 3, a caixa `int_` virou três: os itens das lojas passam por deduplicação e depois limpeza, e o
Open Food Facts passa pela mesma limpeza. As duas saídas limpas alimentam a gold, ainda tracejada.
Depois de salvar, rode `python scripts/render_diagram.py` na raiz (ver "Quando rodar" na Etapa 0).

**Mini-exercício:** faça `parse_quantity_value` aceitar `oz` (1 oz = 28,35 g) só quando for a única unidade.
Primeiro acrescente a linha no unit test, veja falhar, depois altere as macros até passar.

## Etapa 4 — Gold

**Clone novo:** um `dbt build` completo só funciona depois de gerar os embeddings (passo 5). Até lá, use os
builds parciais (`-s`). O `dbt_project.yml` usa `indirect_selection: cautious`, para que um build parcial não rode
testes de tabelas que ficaram de fora.

Diagramas desta etapa (editáveis no draw.io):

![Funil de match](diagrams/funil-match.drawio.svg)

![Modelo gold](diagrams/modelo-gold.drawio.svg)

O funil vai do método mais barato ao mais caro, e cada degrau só vê a sobra do anterior. No modelo gold, um
produto tem muitos mapeamentos e muitos itens; o fato usa só a versão atual do mapeamento.

### 1. Produto canônico (`dim_produto_canonico`)

Pré-requisitos: amostra em `data/raw/off_brasil.parquet` e nenhum outro programa com o `catalog.duckdb` aberto.
Dentro de `catalog/`, com o ambiente virtual ativado:

```bash
dbt build -s +dim_produto_canonico
```

- `dbt build` cria os modelos e roda os testes; `-s` escolhe o que construir; o `+` na frente inclui tudo
  que vem antes do modelo (staging e intermediate).
- Saída esperada: `ERROR=0`.
- Resultado: 1.760 produtos, dos 2.000 da amostra. Ficam de fora os sem código válido ou sem nome.
  1.543 têm marca e 1.336 têm quantidade.

O `product_id` é `md5(code)`: o mesmo código gera sempre o mesmo ID, então reconstruir a tabela não
renumera os produtos.

**Erros comuns:**
- `IO Error: Cannot open file ... catalog.duckdb`: o DuckDB aceita um só processo escrevendo. Feche o
  `duckdb` do terminal (`.quit`) e rode de novo.

**Mini-exercício:** abra o banco com `duckdb -readonly catalog.duckdb` e descubra quantos produtos da
dimensão compartilham o mesmo `product_name_normalized` e `quantity_value`. Pense no que isso causa no match
por texto. Feche com `.quit`.

### 2. Match por código de barras (`int_match__ean`)

Dentro de `catalog/`:

```bash
dbt build -s +int_match__ean
```

- Constrói a silver, a `dim_produto_canonico` e o modelo de match, e roda os testes de todos.
- Saída esperada: `ERROR=0`.
- Dos 1.368 itens, 917 têm código válido (410 sem código e 41 com código errado), e todos casam.

O modelo fica em `models/marts/match/` porque lê a dimensão, que é gold (ADR 0007).

Para ver o resultado: `duckdb -readonly catalog.duckdb`, depois
`select * from int_match__ean limit 20;` e `.quit`.

**Mini-exercício:** escreva uma consulta que liste, por loja, a porcentagem de itens que casaram por código
(um `left join` de `int_lojas__itens` com `int_match__ean`).

### 3. Match por similaridade de texto

Dentro de `catalog/`:

```bash
dbt build -s +int_match__similaridade
```

- Saída esperada: `ERROR=0`.
- `int_match__candidatos_texto` acha o produto de nome mais parecido para todos os itens.
  `int_match__similaridade` fica com os sem match por código, com score a partir de 0,4 e sem empate.
- Dos 451 itens que sobraram do código de barras, 343 casam; 50 ficam abaixo do limiar, 54 empatam e 4
  não têm candidato de quantidade compatível. Somando os dois degraus: 1.260 de 1.368 (92%).

Para testar outro limiar sem editar arquivo:

```bash
dbt build -s +int_match__similaridade --vars '{text_match_threshold: 0.6}'
```

`--vars` troca o valor definido em `dbt_project.yml` só nessa execução.

**Erros comuns:**
- O número de matches não muda depois do teste: o modelo é uma view e guarda o último limiar usado. Rode de
  novo sem `--vars`.

**Mini-exercício:** liste 10 itens empatados (`tied_candidates > 1`) com o nome do item e o do produto. Que
informação desempataria?

### 4. Medir a precisão do match

Pré-requisitos: `dbt build` feito (dentro de `catalog/`), com os embeddings gerados (passo 5), e o `duckdb` do
terminal fechado. Na raiz:

```bash
python scripts/avaliar_match.py
```

- Compara os matches com o gabarito (`data/raw/store_items_truth.parquet`). Só este script e o de calibração o leem.
- Lê limiares e margem do `dbt_project.yml`. `--db` aponta outro banco.

Saída esperada, parte 1 (cada método sozinho, sobre todos os 1.368 itens, sem usar o código de barras):

| Método | Matches | Certos | Precisão | Cobertura |
| --- | --- | --- | --- | --- |
| Texto | 1.086 | 1.029 | 94,8% | 79,4% |
| Embeddings | 825 | 791 | 95,9% | 60,3% |

Os dois acertam 696 itens; só o texto, 333; só os embeddings, 95; nenhum, 244.

Parte 2 (o que está no `fct_itens_loja`):

| Recorte | Matches | Certos | Precisão | Cobertura |
| --- | --- | --- | --- | --- |
| Código de barras | 917 | 917 | 100,0% | 67,0% |
| Texto | 343 | 326 | 95,0% | 25,1% |
| Embedding (confiança baixa) | 31 | 25 | 80,6% | 2,3% |
| Confiança alta | 1.260 | 1.243 | 98,7% | 92,1% |
| Funil completo | 1.291 | 1.268 | 98,2% | 94,4% |

A saída traz também os números da metade dos produtos que não participou da calibração (funil: 98,5% e 93,4%).

Os 100% do código de barras refletem os dados gerados, em que o código errado sempre falha no dígito
verificador. Em dados reais, um código válido do produto errado passaria.

**Mini-exercício:** escreva uma consulta que liste 10 itens do `fct_itens_loja` sem match e pense no que
resolveria cada um.

### 5. Gerar os embeddings dos nomes

Pré-requisitos: `pip install -r requirements.txt` (baixa o PyTorch) e, no Windows, o Visual C++ Redistributable
x64 atualizado (https://aka.ms/vs/17/release/vc_redist.x64.exe). Na ordem:

```bash
cd catalog
dbt build -s +dim_produto_canonico +int_lojas__itens   # o que o script lê
cd ..
python scripts/gerar_embeddings.py                     # grava data/raw/name_embeddings.parquet
cd catalog
dbt build                                              # agora com os testes dos vetores
```

- Saída do script: `4587 textos, vetores de 384 dimensões em data/raw/name_embeddings.parquet`.
- Na primeira execução ele baixa o modelo (algumas centenas de MB) para `~/.cache/huggingface`.
- O modelo e a versão ficam em `scripts/config/embeddings.yml`.
- Rode de novo sempre que os nomes mudarem (nova carga ou mudança nas regras de limpeza).

**Erros comuns:**
- `OSError: [WinError 126] ... torch\lib\shm.dll`: Visual C++ Redistributable antigo. Atualize pelo link acima.
  Aconteceu com a versão 14.36; a 14.44 funcionou.
- `dbt build` reclama que não achou `name_embeddings.parquet`: falta rodar o script.
- Avisos sobre `HF_TOKEN` e `symlinks`: podem ser ignorados.

**Mini-exercício:** no `duckdb`, calcule `list_cosine_similarity` entre os vetores de dois nomes do mesmo
produto e de dois produtos diferentes (`from '../data/raw/name_embeddings.parquet'`) e compare.

### 6. Match por embedding

Pré-requisito: os vetores do passo 5. Dentro de `catalog/`:

```bash
dbt build
```

- Saída esperada: `ERROR=0`.
- `int_match__candidatos_embedding` (tabela) guarda o vizinho mais próximo de cada item, por cosseno, nas duas
  versões do texto. `int_match__embedding` fica com o que o código e o texto não resolveram.
- Com os valores calibrados (nome com marca, limiar 0,88, margem 0,05), casam 31 dos 108 itens que sobraram.
- Os três valores estão em `dbt_project.yml` (`embedding_*`) e aceitam `--vars` para experimentar.

**Erros comuns:**
- O teste `assert_every_name_has_embedding` falha: há nomes sem vetor. Rode `python scripts/gerar_embeddings.py`.

**Mini-exercício:** mude `embedding_match_margin` para 0 com `--vars` e veja quantos itens a mais casam. Olhe
alguns e decida se você aceitaria esses matches.

### 7. Calibrar o limiar e a margem dos embeddings

Pré-requisito: `dbt build` feito. Na raiz:

```bash
python scripts/calibrar_embeddings.py
```

- Escolhe os valores na metade de calibração dos produtos e mede nas duas metades. Os números estão no ADR 0009.
- Saída esperada: `escolhido: limiar 0.88, margem 0.05` para `name_brand`.
- O script não altera nada: copie os valores para as vars `embedding_*` do `dbt_project.yml` e rode `dbt build`.
- `--min-precision 0.9` muda o critério.

**Mini-exercício:** rode com `--min-precision 0.9` e veja quanto de cobertura se ganha na metade de teste.

### 8. Mapeamento versionado (`map_item_loja_produto`)

Dentro de `catalog/`:

```bash
dbt build
```

- Saída esperada: `ERROR=0`. O `build` também roda o snapshot.
- `int_match__funil` junta os três degraus; `snp_match_item_loja` guarda as versões; a tabela final traz
  `valid_from`, `valid_to`, `is_current` e `match_confidence` (`low` para embedding).
- Na primeira carga: 917 por código, 343 por texto e 31 por embedding, todos atuais.
- Para o estado atual, use `where is_current`.

**Cuidado com experimentos:** um `dbt build --vars ...` muda os matches e grava isso no histórico. Para
experimentar limiares sem gravar, exclua o snapshot e o que vem depois:

```bash
dbt build --vars '{text_match_threshold: 0.6}' --exclude snp_match_item_loja+
dbt build   # volta as views e tabelas aos valores do projeto
```

Isso vale para os mini-exercícios anteriores que usam `--vars`.

**Erros comuns:**
- O histórico sumiu: ele fica só no `catalog.duckdb`, fora do git. Apagar o banco apaga o histórico.

**Mini-exercício:** rode o `build` com outro limiar (sem `--exclude`), depois sem `--vars`, e acompanhe um item
com `select * from map_item_loja_produto where store_id = '...' and store_item_id = '...' order by valid_from`.

### 9. Fato dos itens (`fct_itens_loja`)

Dentro de `catalog/`:

```bash
dbt build -s +fct_itens_loja
```

- Saída esperada: `ERROR=0`.
- 1.368 linhas, uma por item: 1.291 com match e 77 sem (`product_id` nulo).
- O teste `assert_fct_has_every_store_item` falha se o fato perder ou duplicar item.

**Mini-exercício:** calcule o preço médio por produto usando só os matches de confiança alta, juntando com
`dim_produto_canonico` para mostrar o nome. Compare com o resultado usando todos.

### 10. Contratos da gold

`dim_produto_canonico`, `map_item_loja_produto` e `fct_itens_loja` têm `contract: enforced: true` no `.yml`,
com o `data_type` de cada coluna. Antes de criar a tabela, o dbt compara o que o SQL devolve com o declarado.

```bash
cd catalog
dbt build --select tag:gold
```

**Erros comuns:**
- `This model has an enforced contract that failed`: a tabela mostrada no erro diz qual coluna diverge
  (tipo, nome ou quantidade). Se a mudança foi proposital, atualize o `.yml`; se não, corrija o SQL.
- Coluna nova no SQL sem entrada no `.yml` também falha.

Para descobrir o tipo de uma coluna: `describe fct_itens_loja;` no `duckdb`.

**Mini-exercício:** troque o `data_type` de `price` para `integer`, rode `dbt build -s fct_itens_loja`, leia o erro
e desfaça com `git checkout -- models/marts/fct_itens_loja.yml`.

### 11. Experimento com o índice vss

Pré-requisitos: `dbt build` e os embeddings gerados. Na raiz:

```bash
python scripts/experimento_vss.py
```

- Monta um índice HNSW em memória (não altera o `catalog.duckdb`) e compara com a busca exata.
- Na primeira vez o DuckDB baixa a extensão (precisa de internet).
- Saída esperada: `índice usado na consulta: sim` e uma tabela por `k` (ver ADR 0010). Os tempos variam com a
  máquina, e os percentuais podem variar um pouco, porque o índice é aproximado.

**O que observar:** o filtro por quantidade vem depois da busca. Com `k=1`, 233 itens ficam sem vizinho
compatível; com `k=20`, nenhum.

**Erros comuns:**
- `índice usado na consulta: NÃO`: o índice só vale para `order by array_cosine_distance(coluna, vetor) limit k`,
  com um vetor constante.

**Mini-exercício:** acrescente `200` à lista de valores de `k` e veja se o tempo e o acerto mudam.
