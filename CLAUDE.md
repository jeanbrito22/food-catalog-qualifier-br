# CLAUDE.md — food-catalog-qualifier-br

Este arquivo dá ao Claude o contexto do projeto. Leia inteiro antes de qualquer tarefa.

## Objetivo do projeto

Projeto de portfólio que simula o trabalho de um time de **Qualificação de Catálogo** num app de delivery:
transformar itens cadastrados de forma bagunçada por várias lojas em um **catálogo padronizado e confiável**,
com métricas certificadas e um agente de text-to-SQL que consulta essas métricas.

Problema exemplo: a mesma Coca-Cola 2L aparece como "Coca 2L", "Refri Coca-Cola 2 litros" e "Coca Cola garrafa 2l"
em lojas diferentes, às vezes sem código de barras (EAN). O projeto liga tudo a um único **produto canônico**.

## Objetivo de aprendizado (MUITO IMPORTANTE)

O dono deste repositório (Jean) está usando o projeto para **aprender**, não só para entregar.
A regra é: **tudo o que o Claude fizer, o Jean precisa conseguir refazer sozinho, sem o Claude.**

Por isso, em toda tarefa:

1. **Explique antes de fazer.** Em 2 a 4 frases: o que vai fazer, por que, e qual alternativa foi descartada.
2. **Passos pequenos.** Uma etapa por vez. Nunca gere várias camadas ou dezenas de arquivos de uma vez.
3. **Mostre os comandos.** Sempre que rodar um comando, mostre o comando exato e explique o que cada parte faz.
   Prefira sugerir que o Jean rode o comando ele mesmo quando for algo novo para ele.
4. **Documente o "como fazer".** Ao terminar cada etapa, atualize `docs/COMO_FAZER.md` com um passo a passo
   reproduzível: pré-requisitos, comandos na ordem, o que esperar como saída e erros comuns.
   O teste é: alguém sem o Claude consegue seguir só esse arquivo?
5. **Registre o aprendizado.** Ao fim de cada sessão, adicione uma entrada em `docs/DIARIO.md` com:
   data, o que foi feito, conceitos novos (com uma explicação curta em português) e dúvidas que ficaram.
6. **Registre decisões técnicas.** Decisões com trade-off viram um ADR curto em `docs/adr/NNNN-titulo.md`
   (contexto, decisão, alternativas, consequências).
7. **Comente o código com o "porquê"**, não o "o quê". Ex.: explique por que a deduplicação usa `row_number()`
   ordenado por `updated_at`, não que "isso deduplica".
8. **Pergunte quando houver escolha de design.** Ofereça 2 ou 3 opções com prós e contras e deixe o Jean decidir.
9. **Ao final de cada etapa, proponha um mini-exercício** para o Jean fixar o conceito
   (ex.: "adicione um teste `accepted_values` na coluna X").
10. **Atualize o diagrama.** Ao final de cada etapa, use a skill `architecture-diagram` para manter
    `docs/diagrams/arquitetura.drawio.svg` igual ao código, com as partes ainda não construídas tracejadas.

## Stack

- **Python 3.11+** com ambiente virtual (`.venv`)
- **DuckDB** como banco local (arquivo `catalog/catalog.duckdb`, fora do git)
- **dbt Core** com o adaptador `dbt-duckdb`
- **MetricFlow** (dbt Semantic Layer local) para métricas
- **sentence-transformers** (modelo multilíngue, roda local) para gerar embeddings dos nomes de produto
- **Extensão `vss` do DuckDB** para busca de vizinhos mais próximos entre os embeddings
- **SQLFluff** para lint de SQL
- **GitHub Actions** para CI
- Dados: **Open Food Facts** (licença ODbL, ver skill `open-food-facts`)
- LLM para text-to-SQL e classificação: a definir (API paga barata ou Ollama local)

## Arquitetura (medallion)

```
Open Food Facts (gabarito)  ──►  gerador de lojas fictícias (dados bagunçados)
                                         │
                                         ▼
bronze   → itens das lojas como chegaram (sem transformação)
silver   → limpeza e padronização (texto, unidades, EAN validado), deduplicação
gold     → dim_produto_canonico, map_item_loja_produto, fct_itens_loja
semantic → métricas no MetricFlow (cobertura e taxa de qualificação do catálogo)
agente   → text-to-SQL que escolhe métricas e chama o MetricFlow, sem SQL livre
```

Conceitos centrais:
- **Produto canônico:** um ID estável por produto real. Quase nunca muda.
- **Tabela de mapeamento:** liga cada item de loja ao produto canônico, com `match_method` (ean, similarity, embedding, llm, manual),
  `match_score` e datas de validade. É o que muda quando um match é corrigido. **ID estável, mapeamento versionado.**
- **Funil de match por custo:** EAN exato primeiro → similaridade de texto → embeddings (busca vetorial) → LLM só no que sobrar.
  Cada degrau mais caro só vê o que o anterior não resolveu (ver `docs/adr/0001-embeddings-no-funil-de-match.md`).

## Estrutura de pastas

```
.claude/skills/        skills do projeto (Open Food Facts, geração de lojas, diagramas)
.claude/commands/      comandos do projeto (/fechar-etapa)
.claude/hooks/         hooks automáticos (commit de checkpoint)
data/raw/              dados baixados (fora do git)
data/seeds/            amostras pequenas versionadas
scripts/               ingestão e geração de dados (Python)
catalog/               projeto dbt: dbt_project.yml, profiles.yml e o banco catalog.duckdb (fora do git)
catalog/models/staging/        silver: um modelo stg_ por source (+ sources.yml)
catalog/models/intermediate/   silver: limpeza, junções e deduplicação (int_)
catalog/models/marts/          gold: tabelas finais (dim_, fct_, map_)
catalog/models/marts/match/    gold: passos do funil de match (int_match__), como view (ADR 0007)
catalog/models/semantic/       semantic models e métricas do MetricFlow
catalog/macros/        macros reutilizáveis (normalização de texto, validação de EAN, dedup)
catalog/tests/         testes customizados
agent/                 text-to-SQL
docs/                  COMO_FAZER.md, DIARIO.md, ROADMAP.md, adr/, diagrams/ (draw.io)
```

## Convenções

- **Nomes:** `snake_case`. Prefixos dbt: `stg_` (silver de staging), `dim_`, `fct_`, `map_`, `int_` (intermediário).
- **Nome dos modelos de staging:** `stg_<source>__<entidade>`, com **duplo underline** separando a source da entidade
  (ex.: `stg_open_food_facts__produtos`). Dentro de cada parte, um underline só. A entidade é o que a linha representa
  (produtos), nunca um filtro como o país: "Brasil" é recorte dos dados, não entidade.
- **Código e nomes de colunas em inglês; documentação e explicações em português.**
- **Todo modelo tem** descrição no `.yml`, descrição de cada coluna e pelo menos `unique` + `not_null` na chave.
- **Modelos gold (`marts`)** usam `contract: enforced: true`.
- **Data contract na entrada** (`contracts/`, padrão ODCS): barra só o que impede o processamento (coluna faltando,
  tipo errado, chave vazia). A bagunça que a silver trata (EAN errado, marca vazia, duplicados) precisa passar.
- **Configuração antes de código:** fontes, regras de limpeza e métricas em YAML. Uma nova categoria de produto
  deve exigir só um arquivo novo, não código novo.
- **Lógica repetida vira macro** (depois de aparecer pela segunda vez).
- **Materialização:** `staging` e `intermediate` como `view`; `marts` como `table`; tabelas grandes como `incremental`
  (explique a estratégia escolhida num ADR).

## Comandos úteis

```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cd catalog               # dbt, mf e sqlfluff rodam de dentro de catalog/ (é onde está o profiles.yml)
dbt deps
dbt build                 # roda modelos + testes
dbt build -s +nome_modelo # só um modelo e o que vem antes dele
sqlfluff lint models/   # de dentro de catalog/
mf query --metrics nome_metrica --group-by dimensao
```

## Versionamento (git)

- Um **hook automático** (`.claude/hooks/auto-commit.sh`) cria um commit de checkpoint local sempre que o Claude
  termina uma resposta com arquivos alterados. Ele não faz push.
- Ao concluir uma **unidade de trabalho com sentido** (um modelo, uma macro, um teste), faça você mesmo um commit
  com mensagem no padrão **Conventional Commits**: `feat:`, `fix:`, `docs:`, `test:`, `refactor:`, `chore:`.
  Ex.: `feat(silver): macro de normalização de unidades`.
- Ao fim de cada etapa, o Jean roda **`/fechar-etapa`**, que revisa, documenta, cria a tag `etapa-N` e faz o push.
- Ensine o Jean a voltar versões quando fizer sentido: `git log --oneline`, `git show`, `git checkout etapa-N`,
  `git checkout <hash> -- arquivo`. Dentro do Claude Code, `/rewind` também volta a um ponto anterior da conversa e do código.

## Economia de tokens

- O modelo padrão do projeto é **`opusplan`** (em `.claude/settings.json`): Opus no modo de planejamento e Sonnet
  na execução, sem troca manual.
- **Leia só o necessário:** abra arquivos específicos, não pastas inteiras. Nunca leia `data/raw/`, `target/` ou `logs/`
  (bloqueados nas permissões).
- **Consultas com limite:** ao inspecionar dados, use `LIMIT 20` e `DESCRIBE`. Nunca imprima tabelas inteiras.
- **Saídas longas:** resuma erros e logs em vez de colar tudo.
- Lembre o Jean de usar **`/clear`** ao começar uma etapa nova e **`/compact`** quando a conversa ficar longa.
  O contexto do projeto continua no `CLAUDE.md` e no `ROADMAP.md`, então nada se perde.
- Mantenha este arquivo enxuto. Detalhes específicos vão para as skills, que só carregam quando usadas.

## Regras de segurança

- **Nunca** commitar credenciais, chaves de API ou o arquivo `.env`. Use `.env.example` como modelo.
- **Nunca** usar dados, nomes de tabelas ou código da Localiza, da DP6 ou de clientes. Só dados públicos.
- Respeitar os limites e a licença do Open Food Facts (ver skill).
- Não rodar comandos destrutivos (`rm -rf`, `git push --force`, `DROP`) sem confirmar com o Jean.

## Roadmap

Ver `docs/ROADMAP.md`. Trabalhe sempre na próxima etapa não concluída e marque o checklist ao terminar.

## Camadas de dados

Os caminhos `models/...` desta seção são relativos a `catalog/`.

- **Bronze:** `data/raw/` (Parquet do jeito que chegou, fora do dbt).
  No dbt, entra só como source, declarada em `models/staging/sources.yml`.
- **Silver:**
  - `models/staging/`: um modelo por source. Só renomeia colunas, acerta tipos e escolhe o idioma, sem regra de negócio. Prefixo `stg_`.
  - `models/intermediate/`: limpeza e junções (deduplicação por `code`, padronização de marca e quantidade). Prefixo `int_`.
- **Gold:** `models/marts/`: tabelas finais e métricas de qualidade do catálogo. Prefixos `fct_` e `dim_`.

A camada medalhão é marcada por **tag**, não por pasta. O `dbt_project.yml` põe `silver` em `staging/` e `intermediate/`
e `gold` em `marts/`. Para rodar uma camada inteira, use a tag, sem depender do nome das pastas:
`dbt build --select tag:silver` ou `dbt build --select tag:gold`. A bronze fica fora do dbt (`data/raw/`) e não tem tag.

Regras:
- Não criar pasta `bronze` dentro de `models/`.
- Modelo nenhum lê de `data/raw/` direto: sempre via `source()`.