# ADR 0002 — Projeto dbt em subpasta e `profiles.yml` versionado

- **Status:** aceita
- **Etapa:** 0 (Fundação)

## Contexto

O repositório tem mais do que o dbt: scripts Python de ingestão (`scripts/`), o agente text-to-SQL (`agent/`),
documentação (`docs/`) e configuração do Claude (`.claude/`). O `dbt init` cria uma pasta própria para o projeto.
Precisávamos decidir onde o projeto dbt mora e onde fica o `profiles.yml`, que diz ao dbt como conectar ao banco.

## Decisão

1. O projeto dbt fica na subpasta **`catalog/`** (nome do projeto dbt: `food_catalog`). O que não é dbt fica fora dela.
2. O **`profiles.yml` fica dentro do repositório**, em `catalog/profiles.yml`, versionado. O dbt procura esse arquivo na
   pasta atual antes de `~/.dbt`, então basta rodar os comandos de dentro de `catalog/`.
3. O banco fica em `catalog/catalog.duckdb`, ignorado pelo Git.

## Alternativas consideradas

- **Projeto dbt na raiz do repositório.** Comandos mais curtos, sem `cd`. Descartada porque mistura os arquivos do dbt
  (`models/`, `macros/`, `tests/`, `target/`) com os do resto do projeto, e a pasta `tests/` do dbt confunde com testes do Python.
- **`profiles.yml` em `~/.dbt/`.** É o padrão do dbt e fica fora do Git, o que faz sentido quando há senhas. Descartada porque o
  DuckDB não tem credencial, e quem clonasse o repositório (ou o CI do GitHub Actions) precisaria criar o arquivo à mão.

## Consequências

- Todo comando `dbt`, `mf` e `sqlfluff` roda de dentro de `catalog/`. Rodar fora dá `Could not find profile named 'food_catalog'`.
- Os caminhos relativos do projeto partem de `catalog/`: a source lê `../data/raw/...`.
- As regras de bloqueio do Claude (`settings.json`) precisam cobrir `catalog/target` e `catalog/logs`.
- Se um dia houver credencial (por exemplo, outro banco), o `profiles.yml` versionado deve passar a ler variáveis de ambiente
  com `env_var()`, e nunca guardar o segredo no arquivo.
