# 0010 — Índice vss fica fora do pipeline

## Contexto
O ADR 0001 previa a busca de vizinhos com a extensão `vss`. O `scripts/experimento_vss.py` comparou o índice
HNSW com a busca exata: 1.362 itens contra 1.759 produtos, um item por consulta.

| k | Tempo | Acha o vizinho exato | Com filtro de quantidade | Itens sem vizinho |
| --- | --- | --- | --- | --- |
| 1 | 7,2 s | 99,6% | 82,9% | 233 |
| 5 | 7,0 s | 99,6% | 96,6% | 41 |
| 20 | 7,1 s | 99,6% | 99,6% | 0 |
| 100 | 6,1 s | 99,8% | 99,7% | 0 |

Sem índice, as mesmas consultas levaram 12,8 s. A criação do índice levou 1,3 s.

## Decisão
O pipeline continua com o cosseno exato (`int_match__candidatos_embedding`). O `vss` fica como experimento.

## Alternativas
- Índice no pipeline: nesse volume o ganho é de segundos, o resultado é aproximado e o filtro por quantidade
  é aplicado depois da busca, o que exige pedir mais vizinhos.

## Consequências
- Resultado exato e reprodutível.
- Com um catálogo muito maior, a busca exata fica cara e a decisão precisa ser revista. Nesse caso, pedir k
  de 20 ou mais antes de filtrar.
