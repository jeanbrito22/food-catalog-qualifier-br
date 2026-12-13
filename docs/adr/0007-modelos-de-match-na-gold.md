# 0007 — Modelos de match ficam na gold

## Contexto
Os modelos `int_match__` são passos intermediários, mas leem a `dim_produto_canonico`, que é gold.
Na pasta `intermediate/` eles herdavam a tag `silver`, e `dbt build --select tag:silver` falharia num banco
novo, porque a dimensão ainda não existiria.

## Decisão
Ficam em `models/marts/match/`, com o prefixo `int_`, materializados como view e com a tag `gold`.

## Alternativas
- Deixar em `intermediate/`: segue a convenção de prefixo, mas quebra a execução por camada.
- Ler o Open Food Facts da silver em vez da dimensão: repetiria o filtro e o cálculo do `product_id`, e os
  dois poderiam divergir.

## Consequências
- A tag `silver` volta a rodar sozinha.
- `marts/` passa a ter views intermediárias além das tabelas finais.
