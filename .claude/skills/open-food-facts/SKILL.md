---
name: open-food-facts
description: Como baixar e consultar produtos do Open Food Facts (base aberta de alimentos com EAN) para servir de gabarito do catálogo. Use ao ingerir dados de produtos, buscar por código de barras ou montar a amostra brasileira.
---

# Open Food Facts

Base aberta e colaborativa de produtos alimentícios do mundo todo, com código de barras (EAN/GTIN), nome,
marca, quantidade e categorias. Neste projeto ela é o **gabarito**: os produtos "verdadeiros" a partir dos
quais geramos as variações bagunçadas das lojas.

## Regra 1: para volume, use o dump em Parquet, não a API

A API tem limite baixo de requisições. Para montar a amostra inicial (centenas ou milhares de produtos),
use o export em Parquet publicado no Hugging Face e leia com DuckDB.

```sql
-- No DuckDB (o caminho hf:// é suportado nativamente)
INSTALL httpfs; LOAD httpfs;

-- 1) Sempre inspecione o schema antes: as colunas mudam com o tempo
DESCRIBE SELECT * FROM 'hf://datasets/openfoodfacts/product-database/food.parquet';

-- 2) Depois filtre só o Brasil e as colunas necessárias, e salve localmente
--    (ajuste os nomes das colunas ao que o DESCRIBE mostrar)
COPY (
  SELECT code, product_name, brands, quantity, categories_tags, countries_tags
  FROM 'hf://datasets/openfoodfacts/product-database/food.parquet'
  WHERE list_contains(countries_tags, 'en:brazil')
  LIMIT 2000
) TO 'data/raw/off_brasil.parquet' (FORMAT parquet);
```

Observações:
- O arquivo completo é grande. Filtre na consulta, não depois de baixar.
- Alguns campos podem vir como lista ou como estrutura por idioma (ex.: nome em pt e en).
  Trate isso na camada silver, não na ingestão.
- Explique ao Jean cada passo e registre o comando final em `docs/COMO_FAZER.md`.

## Cópia congelada da amostra (ver ADR 0003)

O download usa `LIMIT` sem ordem e a base muda, então baixar de novo pode trazer outros produtos.
Por isso a amostra usada no projeto é versionada em `data/seeds/off_brasil.parquet` (cerca de 136 KB).
**Para reproduzir o projeto, restaure a cópia em vez de baixar de novo** (PowerShell, na raiz):

```powershell
New-Item -ItemType Directory -Force data\raw | Out-Null
Copy-Item data\seeds\off_brasil.parquet data\raw\off_brasil.parquet
```

Scripts e dbt continuam lendo de `data/raw/`. Só atualize a cópia de propósito: os nomes em
`data/seeds/store_llm_names.jsonl` dependem destes produtos.

## Regra 2: a API serve para consultas pontuais

Use a API só para buscar poucos produtos por código de barras (por exemplo, para validar um EAN).

```
GET https://world.openfoodfacts.org/api/v2/product/{codigo_de_barras}.json?fields=code,product_name,brands,quantity,categories_tags
```

Limites da API (documentação oficial):
- **100 requisições por minuto** para leitura de produto
- **10 requisições por minuto** para busca (`/api/v2/search`)
- Ultrapassar pode bloquear o IP.

Obrigatório em toda chamada:
- Header **`User-Agent`** identificando o app, no formato `NomeApp/Versão (email)`.
  Ex.: `food-catalog-qualifier-br/0.1 (seu-email@exemplo.com)`. Leia de `OFF_USER_AGENT` no `.env`.
- Pausa entre chamadas (ex.: `time.sleep(1)` para produtos, 6 segundos para busca) e cache local
  das respostas para não repetir requisições.
- Não existe busca por texto livre na API v2, só por filtros (categoria, marca, país etc.).

## Licença

Os dados são **ODbL**. Ao publicar o projeto:
- Cite a fonte no README: "Dados de produtos: Open Food Facts (openfoodfacts.org), licença ODbL".
- Não misture com fontes que proíbam redistribuição.

## Checklist ao usar esta skill

- [ ] Rodou `DESCRIBE` antes de escrever a consulta final
- [ ] Filtrou Brasil e limitou o volume
- [ ] Salvou em `data/raw/` (fora do git) e uma amostra pequena em `data/seeds/` se for versionar
- [ ] Documentou o passo a passo em `docs/COMO_FAZER.md`
