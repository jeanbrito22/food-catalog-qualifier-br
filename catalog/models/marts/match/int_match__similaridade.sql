-- Segundo degrau do funil: só vê o que o código de barras não resolveu.

with candidates as (

    select * from {{ ref('int_match__candidatos_texto') }}

),

matched_by_ean as (

    select * from {{ ref('int_match__ean') }}

)

select
    candidates.store_id,
    candidates.store_item_id,
    candidates.product_id,
    'similarity' as match_method,
    candidates.match_score
from candidates
anti join matched_by_ean
    on
        candidates.store_id = matched_by_ean.store_id
        and candidates.store_item_id = matched_by_ean.store_item_id
where
    candidates.match_score >= {{ var('text_match_threshold') }}
    -- Empate significa que o texto não sabe escolher: o item segue para os embeddings.
    and candidates.tied_candidates = 1
