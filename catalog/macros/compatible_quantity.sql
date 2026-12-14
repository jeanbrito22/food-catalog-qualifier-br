{#- Blocking do match: tamanhos diferentes são produtos diferentes. Sem quantidade em um dos lados não dá para
    afirmar nada, então o par continua valendo (ADR 0006). -#}
{% macro compatible_quantity(left_alias, right_alias) -%}
    (
        {{ left_alias }}.quantity_value is null
        or {{ right_alias }}.quantity_value is null
        or (
            {{ left_alias }}.quantity_value = {{ right_alias }}.quantity_value
            and {{ left_alias }}.quantity_unit = {{ right_alias }}.quantity_unit
        )
    )
{%- endmacro %}
