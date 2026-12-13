{#
    Deixa nome e marca comparáveis entre lojas: "PIRAQUÊ" e "Piraquê" viram "piraque".
    Não corrige erro de digitação: isso é trabalho do match por similaridade, na gold.
#}
{% macro normalize_text(column) %}
    nullif(
        trim(regexp_replace(
            -- Ponto que não separa dois números ("unid.", "c.") é só pontuação.
            regexp_replace(
                regexp_replace(
                    -- A vírgula decimal vira ponto antes de limpar, senão "1,5l" viraria "1 5l".
                    regexp_replace(lower(strip_accents({{ column }})), '([0-9]),([0-9])', '\1.\2', 'g'),
                    '[^a-z0-9.]+', ' ', 'g'
                ),
                '(^|[^0-9])\.+|\.+([^0-9]|$)', '\1 \2', 'g'
            ),
            ' +', ' ', 'g'
        )),
        ''
    )
{%- endmacro %}
