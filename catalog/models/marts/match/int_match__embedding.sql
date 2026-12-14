-- Terceiro degrau do funil: só vê o que o código de barras e o texto não resolveram.

with candidates as (

    select * from {{ ref('int_match__candidatos_embedding') }}
    where text_variant = '{{ var("embedding_text_variant") }}'

),

already_matched as (

    select
        store_id,
        store_item_id
    from {{ ref('int_match__ean') }}
    union all
    select
        store_id,
        store_item_id
    from {{ ref('int_match__similaridade') }}

)

select
    candidates.store_id,
    candidates.store_item_id,
    candidates.product_id,
    'embedding' as match_method,
    candidates.match_score
from candidates
anti join already_matched
    on
        candidates.store_id = already_matched.store_id
        and candidates.store_item_id = already_matched.store_item_id
where
    candidates.match_score >= {{ var('embedding_match_threshold') }}
    and candidates.margin >= {{ var('embedding_match_margin') }}
