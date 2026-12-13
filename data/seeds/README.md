# data/seeds

## store_llm_names.jsonl

Nomes, marcas e quantidades que um LLM (Claude, modelo `haiku`) escreveu simulando o cadastro de
lojas fictícias. Uma linha por par produto + loja.

- Gerado por `scripts/generate_llm_names.py`, com o prompt `scripts/prompts/store_names.md`.
- Versionado porque o LLM responde diferente a cada chamada. Não apague nem gere de novo sem motivo.
- `code` e as colunas `source_*` são o **gabarito**: servem só para montar e avaliar os dados.
  Nenhum modelo dbt pode usá-los para fazer o match.

## Licença

`code` e as colunas `source_*` vêm do [Open Food Facts](https://openfoodfacts.org), sob a licença
[ODbL](https://opendatacommons.org/licenses/odbl/1-0/). As colunas `raw_*` derivam desses dados.
