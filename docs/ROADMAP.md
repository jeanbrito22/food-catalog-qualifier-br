# Roadmap

Uma etapa por vez. Ao terminar cada uma, rode `/fechar-etapa`: ele revisa, atualiza `COMO_FAZER.md`, `DIARIO.md` e o diagrama, marca o checklist, cria a tag `etapa-N` e faz o push. Depois, `/clear` antes da próxima etapa.

## Etapa 0 — Fundação
- [x] Ambiente virtual Python e `requirements.txt` (dbt-duckdb, sqlfluff, dbt-metricflow, python-dotenv, duckdb)
- [x] `dbt init` com perfil apontando para `catalog.duckdb`
- [x] Conferir que o hook de commit automático funciona (fazer uma alteração e ver o commit em `git log --oneline`)
- [x] `dbt debug` rodando sem erro
- [x] Primeiro diagrama `docs/diagrams/arquitetura.drawio.svg` com a arquitetura planejada (tracejado o que ainda não foi construído)

## Etapa 1 — Dados de entrada
- [x] Baixar a amostra brasileira do Open Food Facts (skill `open-food-facts`)
- [x] Gerar os itens das lojas fictícias (skill `store-variations`)

## Etapa 2 — Bronze e staging
A bronze fica em `data/raw/` (fora do dbt) e entra só como source. Os modelos `stg_<source>__<entidade>` ficam em `models/staging/`.
- [x] Source do Open Food Facts declarada (`models/staging/sources.yml`)
- [x] Data contract dos itens das lojas (`contracts/store_items.odcs.yaml`, padrão ODCS) validado com a Data Contract CLI antes do dbt, com ADR
- [x] Source das lojas fictícias declarada
- [x] `stg_open_food_facts__produtos` como view, sem regra de negócio
- [x] `stg_lojas__itens` (itens de todas as lojas) como view, sem regra de negócio
- [x] Teste de freshness em `updated_at`

## Etapa 3 — Silver
- [x] Macros: normalizar texto, padronizar unidades, validar dígito verificador do EAN
- [x] Deduplicação por `store_id` + `store_item_id`, mantendo o `updated_at` mais recente
- [x] Testes genéricos e um teste customizado

## Etapa 4 — Gold
- [x] `dim_produto_canonico` (a partir do gabarito)
- [x] `map_item_loja_produto` com `match_method`, `match_score` e validade
- [x] Match por EAN e por similaridade de texto
- [x] Embeddings dos nomes normalizados com modelo local (sentence-transformers, multilíngue)
- [x] Calibrar o limiar e a margem dos embeddings contra o gabarito
- [x] Comparar precisão: similaridade de texto vs embeddings, contra o gabarito
- [x] `fct_itens_loja` com preço por loja
- [x] Contratos (`contract: enforced: true`) nos modelos gold
- [x] Avaliação: precisão do match comparando com o gabarito
- [ ] Busca de vizinhos com a extensão vss do DuckDB, com limiar de score

## Etapa 5 — Camada semântica
- [ ] Semantic models no MetricFlow
- [ ] Métricas: cobertura do catálogo, taxa de match por método, preço médio por produto
- [ ] Consultas com `mf query` documentadas

## Etapa 6 — Agente text-to-SQL
- [ ] Script que recebe a pergunta, escolhe métrica e filtros e chama o MetricFlow
- [ ] Conjunto de perguntas de teste com respostas esperadas (regressão)

## Etapa 7 — Qualidade e apresentação
- [ ] GitHub Actions: validação do data contract + `dbt build` + `sqlfluff lint` a cada pull request
- [ ] Revisão final dos diagramas (arquitetura, funil de match, modelo gold, fluxo do agente)
- [ ] README final com diagrama, como rodar, decisões e resultados
- [ ] Roteiro de demonstração de 3 minutos para entrevistas
