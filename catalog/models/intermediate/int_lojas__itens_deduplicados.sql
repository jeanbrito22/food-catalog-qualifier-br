-- Uma linha por item de loja. A loja reenvia o mesmo item, e o envio mais recente é o que vale
-- (preço atual). Vem antes da limpeza para as macros não processarem linhas descartadas.

with items as (

    select * from {{ ref('stg_lojas__itens') }}

),

ranked as (

    select
        *,
        row_number() over (
            partition by store_id, store_item_id
            -- O preço só desempata dois envios no mesmo instante: sem desempate, qual linha
            -- "vence" poderia mudar de uma execução para outra.
            order by updated_at desc, price desc
        ) as recency_rank
    from items

)

select
    store_id,
    store_item_id,
    item_name_raw,
    brand_raw,
    quantity_raw,
    ean_raw,
    price,
    updated_at
from ranked
where recency_rank = 1
