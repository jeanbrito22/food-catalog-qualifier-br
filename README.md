# food-catalog-qualifier-br

Qualificação de catálogo de produtos brasileiros com dbt: produto canônico, data contracts, camada semântica e text-to-SQL.

> 🚧 Em construção. Acompanhe o progresso em [docs/ROADMAP.md](docs/ROADMAP.md).

## O problema

O mesmo produto aparece cadastrado de jeitos diferentes em cada loja ("Coca 2L", "Refri Coca-Cola 2 litros",
"Coca Cola garrafa 2l"), muitas vezes sem código de barras. Sem padronização, não dá para comparar preço,
sortimento nem responder perguntas confiáveis sobre o catálogo.

## A solução

Um pipeline em camadas (bronze → silver → gold) que limpa os itens das lojas, liga cada um a um **produto canônico**
por um funil de match (código de barras → similaridade de texto → LLM) e publica **métricas certificadas**
numa camada semântica, consultadas por um agente de text-to-SQL.

## Stack

Python · DuckDB · dbt Core · MetricFlow · SQLFluff · GitHub Actions

## Documentação

- [Roadmap](docs/ROADMAP.md)
- [Como fazer: passo a passo reproduzível](docs/COMO_FAZER.md)
- [Diário de aprendizado](docs/DIARIO.md)

## Fonte dos dados

Dados de produtos: [Open Food Facts](https://world.openfoodfacts.org), licença
[ODbL](https://opendatacommons.org/licenses/odbl/1-0/). Os itens das lojas são fictícios, gerados a partir dessa base.
