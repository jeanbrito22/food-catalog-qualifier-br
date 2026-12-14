-- O fato não pode perder nem duplicar item: a contagem tem que ser igual à da silver.

with fact as (

    select count(*) as total from {{ ref('fct_itens_loja') }}

),

items as (

    select count(*) as total from {{ ref('int_lojas__itens') }}

)

select
    fact.total as fact_total,
    items.total as items_total
from fact
cross join items
where fact.total != items.total
