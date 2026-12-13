-- Um produto canônico por produto real: é a referência à qual os itens das lojas são ligados.

-- A regra ST06 do lint pede colunas calculadas depois das simples; aqui a chave vem primeiro
-- porque é o que se procura numa dimensão.
-- noqa: disable=ST06

with products as (

    select * from {{ ref('int_open_food_facts__produtos') }}

)

select
    -- Hash do código, e não número sequencial: o ID continua o mesmo quando a tabela é reconstruída
    -- ou quando outros produtos entram e saem da base. Só muda se o próprio código for corrigido.
    md5(code) as product_id,
    code as ean,
    product_name_raw as product_name,
    nullif(product_name, '') as product_name_normalized,
    brand,
    quantity_value,
    quantity_unit,
    category_tags
from products
-- Sem código válido não há como confiar na identidade do produto. O filtro olha o nome original: um nome
-- em outro alfabeto fica vazio depois de normalizado, mas o produto ainda casa pelo código.
where
    is_valid_code
    and nullif(trim(product_name_raw), '') is not null
