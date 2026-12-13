---
name: store-variations
description: Como gerar os itens bagunçados de lojas fictícias a partir do gabarito do Open Food Facts, mantendo a resposta certa para medir o match. Use ao criar ou ampliar os dados de entrada da camada bronze.
---

# Gerar variações de lojas fictícias

Nenhuma base pública tem a "bagunça" real de cadastro das lojas. Então ela é **gerada** a partir do gabarito
(produtos do Open Food Facts), guardando sempre qual produto real cada item representa. Isso permite medir
a precisão do match depois.

## Decisões já tomadas (ADR 0003) — não perguntar de novo

- O texto (`raw_name`, `raw_brand`, `raw_quantity`) vem de um LLM, via `claude -p` (login da assinatura,
  modelo `haiku`): `scripts/generate_llm_names.py`, prompt em `scripts/prompts/store_names.md`.
- A resposta do LLM é versionada em `data/seeds/store_llm_names.jsonl`. **Não gerar de novo** sem o Jean pedir.
- EAN, preço, datas, duplicados, maiúsculas sem acento, erro de digitação e marca vazia são do Python,
  com proporções em `scripts/config/store_items.yml`.
- Saída em Parquet, em dois arquivos: `data/raw/store_items.parquet` (o pipeline lê) e
  `data/raw/store_items_truth.parquet` (só a avaliação lê).
- Cada loja vende de 40% a 80% dos 200 produtos.

## Saída esperada

Arquivo `data/raw/store_items.parquet` com as colunas abaixo, menos `truth_code`, que fica em
`store_items_truth.parquet`:

| Coluna | Descrição |
| --- | --- |
| store_id | ID da loja fictícia (ex.: `store_001`) |
| store_item_id | ID do item na loja (único por loja) |
| raw_name | Nome como a loja cadastrou (bagunçado) |
| raw_brand | Marca como a loja escreveu, às vezes vazia |
| raw_quantity | Quantidade em texto livre ("2L", "2 litros", "2000ml") |
| raw_ean | Código de barras; às vezes vazio, às vezes com erro |
| price | Preço em reais |
| updated_at | Data/hora da última atualização |
| truth_code | **Gabarito:** EAN real do produto (usado só para avaliar, nunca no pipeline) |

## Tipos de bagunça a simular (com proporções sugeridas)

- Abreviações e apelidos: "Coca" para Coca-Cola, "Refri", "Refrig." — comum
- Unidades diferentes: "2L", "2 litros", "2000ml", "2 lt" — comum
- Ordem trocada e palavras extras: "Garrafa Coca Cola 2l gelada" — comum
- Caixa e acentos: tudo maiúsculo, sem acento — comum
- Erros de digitação: "Coca Cloa" — ~5%
- EAN ausente: ~30% dos itens
- EAN com dígito errado (falha no dígito verificador): ~3%
- Duplicados no mesmo lote: o mesmo item da mesma loja duas vezes, com `updated_at` diferente — ~2%
- Atualizações atrasadas: itens com `updated_at` até 3 dias antes da carga — ~5%

## Como gerar

Regras:
- Use semente fixa (`seed` no YAML) para o resultado ser sempre o mesmo.
- Comece pequeno: ~200 produtos do gabarito × 10 lojas.
- `truth_code` serve **só** para avaliação. Nenhum modelo dbt de produção pode usá-lo para fazer o match.

## Checklist

- [ ] Script em `scripts/generate_store_items.py`, com docstring explicando cada tipo de bagunça
- [ ] Proporções configuráveis num YAML, não fixas no código
- [ ] Resultado reproduzível (semente fixa)
- [ ] Passo a passo em `docs/COMO_FAZER.md`
