-- Melhor candidato por texto para TODOS os itens, inclusive os que têm código de barras: assim a
-- avaliação compara os métodos sobre o mesmo conjunto. Quem filtra o funil é o int_match__similaridade.

with items as (

    select
        store_id,
        store_item_id,
        quantity_value,
        quantity_unit,
        string_split(item_name, ' ') as words
    from {{ ref('int_lojas__itens') }}

),

products as (

    select
        product_id,
        quantity_value,
        quantity_unit,
        string_split(product_name_normalized, ' ') as words
    from {{ ref('dim_produto_canonico') }}
    where product_name_normalized is not null

),

scored as (

    select
        items.store_id,
        items.store_item_id,
        products.product_id,
        -- Jaccard de palavras: em comum / total distinto. Ignora a ordem (ADR 0008).
        len(list_intersect(items.words, products.words))
        / len(list_distinct(list_concat(items.words, products.words)))
            as match_score
    from items
    -- Blocking: tamanhos diferentes são produtos diferentes. Sem quantidade em um dos lados não dá
    -- para afirmar nada, então o par continua valendo (ADR 0006).
    inner join products
        on
            items.quantity_value is null
            or products.quantity_value is null
            or (
                items.quantity_value = products.quantity_value
                and items.quantity_unit = products.quantity_unit
            )

),

best as (

    select *
    from scored
    qualify match_score = max(match_score) over (partition by store_id, store_item_id)

)

select
    store_id,
    store_item_id,
    match_score,
    -- Em caso de empate fica um só, sempre o mesmo, e "tied_candidates" avisa que houve empate.
    min(product_id) as product_id,
    count(*) as tied_candidates
from best
group by store_id, store_item_id, match_score
