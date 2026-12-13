{#
    Valida o dígito verificador de um GTIN (8, 12, 13 ou 14 dígitos; o EAN-13 é um deles).
    Completar com zeros à esquerda até 14 permite uma conta só para todos os tamanhos: os pesos
    3 e 1 se alternam a partir da esquerda e a soma precisa ser múltipla de 10.
#}
{% macro is_valid_gtin(column) %}
    -- O "case" garante que só textos numéricos chegam à conversão para inteiro.
    case
        when regexp_full_match({{ column }}, '[0-9]{8}|[0-9]{12,14}')
            then list_sum(list_transform(
                range(1, 15),
                i -> substr(lpad({{ column }}, 14, '0'), i, 1)::integer * if(i % 2 = 1, 3, 1)
            )) % 10 = 0
        else false
    end
{%- endmacro %}
