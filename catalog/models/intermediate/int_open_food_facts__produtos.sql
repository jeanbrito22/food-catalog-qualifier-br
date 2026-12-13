-- Gabarito limpo com as mesmas macros das lojas: o match só compara bem se os dois lados
-- passaram pela mesma regra.

with products as (

    select * from {{ ref('stg_open_food_facts__produtos') }}

),

ranked as (

    select
        *,
        -- A base é colaborativa: se um código vier repetido, vale a edição mais recente.
        row_number() over (
            partition by code
            order by updated_at desc, product_name asc
        ) as recency_rank
    from products

)

select
    code,
    product_name as product_name_raw,
    {{ normalize_text('product_name') }} as product_name,
    brand as brand_raw,
    -- "brand" pode listar várias marcas separadas por vírgula; a primeira é a principal.
    {{ normalize_text("split_part(brand, ',', 1)") }} as brand,
    quantity_raw,
    {{ parse_quantity_value('quantity_raw') }} as quantity_value,
    {{ parse_quantity_unit('quantity_raw') }} as quantity_unit,
    {{ is_valid_gtin('code') }} as is_valid_code,
    category_tags,
    updated_at
from ranked
where recency_rank = 1
