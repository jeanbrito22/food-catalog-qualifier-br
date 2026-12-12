-- Staging do Open Food Facts: só renomeia colunas, acerta tipos e escolhe o idioma do nome.
-- Sem regra de negócio: não deduplica, não limpa texto e não valida EAN (isso é da camada intermediate).

with source as (

    select * from {{ source('open_food_facts', 'off_brasil') }}

),

names as (

    -- product_name é uma lista de pares {lang, text}. Extraímos o nome em português e o do idioma
    -- principal do cadastro ('main') em colunas separadas, para a escolha e o registro de
    -- "de onde veio o nome" usarem exatamente as mesmas expressões.
    select
        *,
        list_filter(product_name, x -> x.lang = 'pt')[1].text as name_pt,
        list_filter(product_name, x -> x.lang = 'main')[1].text as name_main
    from source

),

renamed as (

    -- Colunas simples primeiro e as calculadas depois (regra ST06 do sqlfluff).
    select
        code,
        brands as brand,
        quantity as quantity_raw,
        categories_tags as category_tags,
        countries_tags as country_tags,
        lang as main_language_code,

        -- Prefere português; sem ele, usa o idioma principal. Quem não tem nenhum fica nulo:
        -- descartar esses produtos seria decisão de negócio, não de staging.
        coalesce(name_pt, name_main) as product_name,

        -- De onde veio o nome ('pt', 'main' ou nulo), para medir depois quantos produtos não têm
        -- nome em português sem precisar voltar à lista original.
        case
            when name_pt is not null then 'pt'
            when name_main is not null then 'main'
        end as product_name_lang,

        -- O dado vem em segundos desde 1970. Convertido para timestamp, ganha o nome que a
        -- deduplicação vai usar para ficar com o registro mais recente.
        to_timestamp(last_modified_t) as updated_at

    from names

)

select * from renamed
