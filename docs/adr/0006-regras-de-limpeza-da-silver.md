# 0006 — Regras de limpeza da silver

## Contexto
O match da gold compara itens das lojas com o Open Food Facts. Os dois lados precisam do mesmo formato,
e uma limpeza que inventa valor vira match errado.

## Decisão
- Quantidade em duas colunas, número e unidade base (g, ml, un).
- Só o formato "um número e uma unidade" é lido; composto ou sem unidade fica nulo.
- Código de barras aceito com 8, 12, 13 ou 14 dígitos e dígito verificador correto (GTIN). O inválido
  vira nulo em `ean`, com o motivo em `ean_status`.
- Open Food Facts limpo com as mesmas macros já na Etapa 3; a marca principal é a primeira da lista.
- Erro de digitação não é corrigido na silver: é trabalho do match.

## Alternativas
- Quantidade em texto (`270g`) ou na unidade original: não permite comparar `1kg` com `1000g`.
- Ler o primeiro número de um composto: cobre mais, mas erra o peso total.
- Aceitar só EAN-13: recusaria EAN-8 legítimo.

## Consequências
- Nas lojas, 1.329 de 1.368 itens (97%) têm quantidade.
- No Open Food Facts, 1.368 de 2.000 têm; 86 têm texto que não foi lido (número sem unidade, `oz`, compostos)
  e os demais vêm vazios. O match não pode exigir quantidade.
