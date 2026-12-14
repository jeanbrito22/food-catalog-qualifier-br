-- Vizinho mais próximo pelo vetor do nome, para TODOS os itens e as duas versões do texto, para a
-- avaliação comparar. Tabela, e não view: são milhões de comparações de vetores.
{{ config(materialized='table') }}

with items as (

    select * from {{ ref('int_lojas__itens') }}

),

products as (

    select * from {{ ref('dim_produto_canonico') }}
    where product_name_normalized is not null

),

embeddings as (

    select * from {{ source('embeddings', 'name_embeddings') }}

),

-- O texto de cada versão precisa ser montado igual ao scripts/gerar_embeddings.py, que é a chave da junção.
item_texts as (

    select
        store_id,
        store_item_id,
        quantity_value,
        quantity_unit,
        'name' as text_variant,
        item_name as input_text
    from items
    union all
    select
        store_id,
        store_item_id,
        quantity_value,
        quantity_unit,
        'name_brand' as text_variant,
        concat_ws(' ', item_name, brand) as input_text
    from items

),

product_texts as (

    select
        product_id,
        quantity_value,
        quantity_unit,
        'name' as text_variant,
        product_name_normalized as input_text
    from products
    union all
    select
        product_id,
        quantity_value,
        quantity_unit,
        'name_brand' as text_variant,
        concat_ws(' ', product_name_normalized, brand) as input_text
    from products

),

item_vectors as (

    select
        item_texts.*,
        embeddings.embedding
    from item_texts
    inner join embeddings
        on item_texts.input_text = embeddings.input_text

),

product_vectors as (

    select
        product_texts.*,
        embeddings.embedding
    from product_texts
    inner join embeddings
        on product_texts.input_text = embeddings.input_text

),

scored as (

    select
        items.store_id,
        items.store_item_id,
        items.text_variant,
        products.product_id,
        list_cosine_similarity(items.embedding, products.embedding) as match_score
    from item_vectors as items
    inner join product_vectors as products
        on
            items.text_variant = products.text_variant
            and {{ compatible_quantity('items', 'products') }}

),

top_two as (

    select
        *,
        row_number() over (
            partition by store_id, store_item_id, text_variant
            order by match_score desc, product_id asc
        ) as rank_position
    from scored
    qualify rank_position <= 2

)

select
    store_id,
    store_item_id,
    text_variant,
    max(product_id) filter (where rank_position = 1) as product_id,
    max(match_score) filter (where rank_position = 1) as match_score,
    -- Distância para o segundo colocado: perto de zero quer dizer que o modelo não sabe escolher.
    max(match_score) filter (where rank_position = 1)
    - coalesce(max(match_score) filter (where rank_position = 2), 0) as margin
from top_two
group by store_id, store_item_id, text_variant
