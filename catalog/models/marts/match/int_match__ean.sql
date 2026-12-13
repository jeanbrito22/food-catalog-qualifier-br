-- Primeiro degrau do funil: o mais barato e o mais confiável. O que não casar aqui segue para o texto.

with items as (

    select * from {{ ref('int_lojas__itens') }}

),

products as (

    select * from {{ ref('dim_produto_canonico') }}

)

select
    items.store_id,
    items.store_item_id,
    products.product_id,
    'ean' as match_method,
    -- Código igual não tem grau de semelhança: o score é o máximo, na mesma escala dos outros métodos.
    cast(1.0 as double) as match_score
from items
-- "ean" só vem preenchido quando o dígito verificador confere, então um código errado não casa.
inner join products
    on items.ean = products.ean
