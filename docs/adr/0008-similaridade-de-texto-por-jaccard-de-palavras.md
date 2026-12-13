# 0008 — Similaridade de texto: Jaccard de palavras, limiar 0,4, empate sem match

## Contexto
O segundo degrau do funil precisa de uma medida de semelhança entre nomes e de um limiar. A medição usou
660 itens da metade dos produtos reservada para calibração, ignorando o código de barras.

| Métrica | Acerto do 1º colocado |
| --- | --- |
| Jaccard de palavras | 82,3% |
| Jaccard de palavras com a marca | 81,7% |
| Jaro-Winkler | 76,4% |
| Jaro-Winkler com palavras ordenadas | 72,6% |

Com Jaccard de palavras, o limiar 0,4 deu cobertura de 93% e precisão de 84,9%; o 0,6, 74% e 85,5%.

## Decisão
Jaccard de palavras, limiar 0,4 (var `text_match_threshold`), e empate no maior score fica sem match.

## Alternativas
- Limiar 0,6: perde 19 pontos de cobertura para ganhar 0,6 de precisão.
- Jaro-Winkler: compara letras em sequência e sofre com palavras fora de ordem.

## Consequências
- Erro de digitação faz a palavra inteira não contar. Esses casos dependem dos embeddings.
- Os números da tabela não incluem a regra de empate. No funil, medindo só o que o código de barras não
  resolveu, ela leva a precisão do texto de 86,4% para 95,0% e deixa 54 itens para os embeddings.
