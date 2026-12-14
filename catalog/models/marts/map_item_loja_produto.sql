-- Liga cada item de loja ao produto canônico, com o histórico: o produto tem ID estável, o mapeamento é
-- que muda quando um match é corrigido.
-- A regra ST06 do lint pede colunas calculadas depois das simples; aqui a chave vem primeiro.
-- noqa: disable=ST06

with history as (

    select * from {{ ref('snp_match_item_loja') }}

)

select
    md5(concat_ws('|', store_id, store_item_id, cast(dbt_valid_from as varchar))) as mapping_id,
    store_id,
    store_item_id,
    product_id,
    match_method,
    match_score,
    -- Embedding entra no funil, mas marcado: na sobra que ele resolve, a precisão medida fica perto de 80%
    -- (ADR 0009). Quem consome pode filtrar ou mandar para revisão.
    case when match_method = 'embedding' then 'low' else 'high' end as match_confidence,
    cast(dbt_valid_from as timestamp) as valid_from,
    cast(dbt_valid_to as timestamp) as valid_to,
    dbt_valid_to is null as is_current
from history
