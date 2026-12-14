-- Um nome sem vetor sumiria do match em silêncio. Falhou? Rode de novo o scripts/gerar_embeddings.py.

with names as (

    select
        item_name as base_name,
        brand
    from {{ ref('int_lojas__itens') }}
    union all
    select
        product_name_normalized as base_name,
        brand
    from {{ ref('dim_produto_canonico') }}

),

texts as (

    select base_name as input_text from names
    where nullif(base_name, '') is not null
    union all
    select concat_ws(' ', base_name, brand) as input_text from names
    where nullif(base_name, '') is not null

)

select texts.input_text
from texts
anti join {{ source('embeddings', 'name_embeddings') }} as embeddings
    on texts.input_text = embeddings.input_text
