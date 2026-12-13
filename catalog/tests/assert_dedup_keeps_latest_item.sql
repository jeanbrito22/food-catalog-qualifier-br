-- Teste customizado: a deduplicação não pode perder um item nem ficar com um envio antigo.
-- O unit test prova a lógica com dados inventados; este confere os dados reais.
-- Cada linha devolvida é um item errado.

with expected as (

    select
        store_id,
        store_item_id,
        max(updated_at) as latest_updated_at
    from {{ ref('stg_lojas__itens') }}
    group by store_id, store_item_id

),

deduplicated as (

    select * from {{ ref('int_lojas__itens_deduplicados') }}

)

select
    expected.store_id,
    expected.store_item_id
from expected
left join deduplicated
    on
        expected.store_id = deduplicated.store_id
        and expected.store_item_id = deduplicated.store_item_id
where deduplicated.updated_at is distinct from expected.latest_updated_at
