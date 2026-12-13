{#
    Transforma a quantidade em texto livre em número + unidade base (g, ml ou un).
    Só aceita o formato "um número e uma unidade". Composto ("80g + 5g") fica nulo de propósito:
    pegar o primeiro número inventaria um peso errado, e o nulo é visível nas métricas.
#}
{% macro quantity_pattern() -%}
    '^([0-9]+(?:[.,][0-9]+)?) *(mg|g|gr|grs|grama|gramas|kg|kilo|kilos|quilo|quilos|ml|mililitros|cl|l|lt|lts|litro|litros|un|unid|unidade|unidades)$'
{%- endmacro %}


{% macro quantity_number(column) -%}
    replace(nullif(regexp_extract(lower(trim({{ column }})), {{ quantity_pattern() }}, 1), ''), ',', '.')::decimal(12, 4)
{%- endmacro %}


{% macro quantity_unit_text(column) -%}
    regexp_extract(lower(trim({{ column }})), {{ quantity_pattern() }}, 2)
{%- endmacro %}


{% macro parse_quantity_value(column) %}
    (
        {{ quantity_number(column) }}
        * case
            when {{ quantity_unit_text(column) }} in ('kg', 'kilo', 'kilos', 'quilo', 'quilos') then 1000
            when {{ quantity_unit_text(column) }} in ('l', 'lt', 'lts', 'litro', 'litros') then 1000
            when {{ quantity_unit_text(column) }} = 'cl' then 10
            when {{ quantity_unit_text(column) }} = 'mg' then 0.001
            else 1
        end
    )::decimal(12, 3)
{%- endmacro %}


{% macro parse_quantity_unit(column) %}
    case
        when {{ quantity_unit_text(column) }} in ('mg', 'g', 'gr', 'grs', 'grama', 'gramas') then 'g'
        when {{ quantity_unit_text(column) }} in ('kg', 'kilo', 'kilos', 'quilo', 'quilos') then 'g'
        when {{ quantity_unit_text(column) }} in ('ml', 'mililitros', 'cl', 'l', 'lt', 'lts', 'litro', 'litros') then 'ml'
        when {{ quantity_unit_text(column) }} in ('un', 'unid', 'unidade', 'unidades') then 'un'
    end
{%- endmacro %}
