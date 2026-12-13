-- Itens das lojas limpos, um por linha. As colunas "_raw" continuam ao lado das limpas para dar
-- para auditar o que cada regra fez.

with items as (

    select * from {{ ref('int_lojas__itens_deduplicados') }}

),

classified as (

    select
        *,
        case
            when nullif(trim(ean_raw), '') is null then 'missing'
            when {{ is_valid_gtin('trim(ean_raw)') }} then 'valid'
            else 'invalid'
        end as ean_status
    from items

)

select
    store_id,
    store_item_id,
    item_name_raw,
    {{ normalize_text('item_name_raw') }} as item_name,
    brand_raw,
    {{ normalize_text('brand_raw') }} as brand,
    quantity_raw,
    {{ parse_quantity_value('quantity_raw') }} as quantity_value,
    {{ parse_quantity_unit('quantity_raw') }} as quantity_unit,
    ean_raw,
    -- Só o código válido segue: um EAN errado usado no match ligaria o item ao produto errado.
    case when ean_status = 'valid' then trim(ean_raw) end as ean,
    ean_status,
    price,
    updated_at
from classified
