-- Os três degraus juntos, no máximo um match por item: cada degrau já exclui o que os anteriores resolveram.

with matches as (

    select * from {{ ref('int_match__ean') }}
    union all
    select * from {{ ref('int_match__similaridade') }}
    union all
    select * from {{ ref('int_match__embedding') }}

)

select
    store_id,
    store_item_id,
    product_id,
    match_method,
    -- Arredondado porque o snapshot compara este valor: ruído na 10ª casa não pode virar versão nova.
    cast(round(match_score, 4) as decimal(5, 4)) as match_score
from matches
