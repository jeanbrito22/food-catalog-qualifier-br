# 0009 — Match por embedding: nome com marca, limiar 0,88, margem 0,05

## Contexto
O degrau de embeddings precisa de uma versão do texto, um limiar e uma margem sobre o segundo colocado.
`scripts/calibrar_embeddings.py` testa as combinações contra o gabarito. A escolha usa só a metade de
calibração dos produtos, com o critério definido antes: maior cobertura com precisão de pelo menos 95%,
sobre todos os itens, ignorando o código de barras. Modelo: ver `scripts/config/embeddings.yml`.

## Números

Sem limiar nem margem, na calibração: só o nome acerta 71,7%; nome com marca, 77,7%.

| Versão (limiar, margem) | Itens | Metade | Precisão | Cobertura | Certos / matches |
| --- | --- | --- | --- | --- | --- |
| Só nome (0,68; 0,08) | todos | calibração | 96,0% | 53,0% | 336 / 350 |
| Só nome (0,68; 0,08) | todos | teste | 97,3% | 51,9% | 354 / 364 |
| Só nome (0,68; 0,08) | sobra do funil | calibração | 100,0% | 8,3% | 4 / 4 |
| Só nome (0,68; 0,08) | sobra do funil | teste | 83,3% | 10,7% | 5 / 6 |
| **Nome com marca (0,88; 0,05)** | todos | calibração | 95,5% | 61,2% | 386 / 404 |
| **Nome com marca (0,88; 0,05)** | todos | teste | 96,2% | 60,0% | 405 / 421 |
| **Nome com marca (0,88; 0,05)** | sobra do funil | calibração | 77,8% | 37,5% | 14 / 18 |
| **Nome com marca (0,88; 0,05)** | sobra do funil | teste | 84,6% | 23,2% | 11 / 13 |

## Decisão
Nome com marca, limiar 0,88 e margem 0,05 (vars `embedding_*`).

## Alternativas
- Só o nome: erra menos na sobra do funil, mas casa só 10 itens nela, contra 31.
- Calibrar só na sobra do funil: é o que o degrau vê, mas são 48 itens na calibração, pouco para escolher.
- Não usar embeddings no funil: mantém a precisão do funil em 98,7%, com cobertura de 92,1%.

## Consequências
- Na sobra do funil a precisão fica bem abaixo dos 95% do critério: são os itens mais difíceis. Juntando as
  duas metades, o degrau acerta 25 de 31.
- O funil passa de 92,1% para 94,4% de cobertura e de 98,7% para 98,2% de precisão.
- As amostras da sobra são pequenas: poucos itens mudam bastante a porcentagem.
- Trocar o modelo ou a limpeza dos nomes exige calibrar de novo.

## Comparação com o texto
Cada método sozinho, sobre todos os itens, ignorando o código de barras (`scripts/avaliar_match.py`):

| Método | Precisão | Cobertura | Metade de teste |
| --- | --- | --- | --- |
| Texto | 94,8% | 79,4% | 95,7% / 78,1% |
| Embeddings | 95,9% | 60,3% | 96,2% / 59,5% |

O texto cobre bem mais com precisão parecida, e é mais barato: a ordem do funil (ADR 0001) se mantém. Os
métodos se complementam: 95 itens são acertados só pelos embeddings.
