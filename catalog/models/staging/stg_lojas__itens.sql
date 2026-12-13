-- Staging dos itens das lojas: só renomeia colunas e garante os tipos.
-- Sem regra de negócio: duplicados, EAN errado e marca vazia continuam aqui (a camada intermediate trata).

with source as (

    select * from {{ source('lojas', 'store_items') }}

),

renamed as (

    select
        store_id,
        store_item_id,

        -- "raw" marca que o texto ainda é o que a loja digitou: a versão limpa, na intermediate,
        -- precisa de um nome diferente para as duas não se confundirem.
        raw_name as item_name_raw,
        raw_brand as brand_raw,
        raw_quantity as quantity_raw,
        raw_ean as ean_raw,

        -- Tipos declarados mesmo já vindo certos do Parquet: se o arquivo mudar, o resto do
        -- projeto continua recebendo o mesmo tipo (ou o erro aparece aqui).
        price::decimal(10, 2) as price,
        updated_at::timestamp as updated_at

    from source

)

select * from renamed
