-- Um item de loja por linha, com o preço e o produto a que está ligado hoje.
-- A regra ST06 do lint pede colunas calculadas depois das simples; aqui a chave vem primeiro.
-- noqa: disable=ST06

with items as (

    select * from {{ ref('int_lojas__itens') }}

),

current_matches as (

    select * from {{ ref('map_item_loja_produto') }}
    where is_current

)

select
    md5(concat_ws('|', items.store_id, items.store_item_id)) as item_key,
    items.store_id,
    items.store_item_id,
    current_matches.product_id,
    items.item_name_raw,
    items.price,
    items.updated_at,
    current_matches.match_method,
    current_matches.match_confidence,
    current_matches.product_id is not null as is_matched
from items
-- left join: item sem match precisa continuar aqui, senão a cobertura do catálogo pareceria 100%.
left join current_matches
    on
        items.store_id = current_matches.store_id
        and items.store_item_id = current_matches.store_item_id
