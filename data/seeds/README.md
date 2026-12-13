# data/seeds

## store_llm_names.jsonl

Nomes, marcas e quantidades que um LLM (Claude, modelo `haiku`) escreveu simulando o cadastro de
lojas fictícias. Uma linha por par produto + loja.

- Gerado por `scripts/generate_llm_names.py`, com o prompt `scripts/prompts/store_names.md`.
- Versionado porque o LLM responde diferente a cada chamada. Não apague nem gere de novo sem motivo.
- `code` e as colunas `source_*` são o **gabarito**: servem só para montar e avaliar os dados.
  Nenhum modelo dbt pode usá-los para fazer o match.

## off_brasil.parquet

Cópia congelada da amostra brasileira baixada por `scripts/baixar_off_brasil.py`. O download não é
repetível (a base muda e o `LIMIT` não tem ordem), então restaure esta cópia em vez de baixar de novo
(PowerShell, na raiz):

```powershell
New-Item -ItemType Directory -Force data\raw | Out-Null
Copy-Item data\seeds\off_brasil.parquet data\raw\off_brasil.parquet
```

## Licença

`off_brasil.parquet`, `code` e as colunas `source_*` vêm do [Open Food Facts](https://openfoodfacts.org), sob a licença
[ODbL](https://opendatacommons.org/licenses/odbl/1-0/). As colunas `raw_*` derivam desses dados.
