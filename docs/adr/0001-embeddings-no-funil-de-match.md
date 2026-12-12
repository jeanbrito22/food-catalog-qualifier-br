# ADR 0001 — Embeddings no funil de match

- **Status:** aceita
- **Etapa:** 4 (Gold)

## Contexto

O funil de match liga cada item de loja a um produto canônico, gastando o mínimo possível em cada item:
EAN exato → similaridade de texto → LLM. Falta um degrau no meio. A similaridade de texto compara
**letras** (por exemplo, trigramas), então erra quando duas descrições têm o mesmo sentido com palavras diferentes:
"Refri Coca 2 litros" e "Coca-Cola garrafa 2l" compartilham poucos trechos de texto. Esses casos hoje cairiam
direto no LLM, que é o degrau mais caro e mais lento.

Há também um objetivo de aprendizado: praticar a parte de **recuperação** de um pipeline RAG
(transformar texto em vetor, indexar e buscar vizinhos), com dados que o projeto já tem.

## Decisão

Acrescentar um degrau de **embeddings** entre a similaridade de texto e o LLM:

```
EAN exato → similaridade de texto → embeddings (busca vetorial) → LLM só no que sobrar
```

- Os nomes **normalizados** (camada silver) viram vetores com um modelo local do `sentence-transformers`, multilíngue
  (precisa entender português).
- Os vetores dos produtos canônicos ficam no DuckDB, e a busca dos vizinhos mais próximos usa a extensão `vss`.
- Só vale o match se o score de similaridade passar de um **limiar**. Abaixo dele, o item segue para o LLM.
  O limiar será calibrado contra o gabarito do Open Food Facts.
- O match grava `match_method = 'embedding'` e o `match_score` correspondente na tabela de mapeamento.

### Por que não há chunking

Em RAG com documentos, o texto é quebrado em pedaços (chunks) porque o documento é maior do que o modelo
consegue representar bem de uma vez. Aqui isso não se aplica: um nome de produto tem poucas palavras
(algo como "Coca-Cola Original 2L"), cabe inteiro no modelo e carrega um único significado.
Cada item vira **um vetor**. Quebrar um nome curto só descartaria contexto.

## Alternativas consideradas

1. **Só similaridade de texto.** Mais simples e sem dependências novas. Descartada porque não captura sinônimos
   e variações de escrita, e empurra esses casos para o LLM, aumentando o custo.
2. **LLM direto, sem embeddings.** Maior flexibilidade e nenhum modelo extra para manter. Descartada pelo custo e pela
   latência em volume, e porque tira o ganho de ensinar o funil a resolver barato o que dá para resolver barato.
3. **Banco vetorial externo (pgvector ou Chroma).** Mais recursos e escala. Descartada porque o projeto roda local
   em um arquivo DuckDB, e um segundo serviço aumentaria a infraestrutura sem necessidade nesse volume.
   A extensão `vss` mantém tudo no mesmo banco.

## Consequências

- **Custo:** sem custo por chamada, porque o modelo roda local. O gasto é de CPU e tempo na geração dos vetores,
  que se faz uma vez por nome. O LLM passa a receber menos itens.
- **Precisão:** deve cobrir variações de escrita que a similaridade de texto perde, mas pode errar entre produtos
  parecidos (sabores, tamanhos ou marcas diferentes com nomes próximos). Por isso o limiar e a avaliação contra
  o gabarito são parte da etapa, e os itens duvidosos continuam indo para o LLM.
- **Dependência de modelo local:** o projeto passa a depender do `sentence-transformers` (e do PyTorch), o que aumenta
  o tamanho da instalação e exige baixar o modelo na primeira execução. A versão do modelo precisa ser fixada, porque
  trocar de modelo muda todos os vetores e obriga a recalcular tudo.
- **Extensão `vss`:** é experimental no DuckDB, e a persistência do índice em disco tem ressalvas. Se atrapalhar,
  a busca por força bruta (similaridade de cosseno entre todos os vetores) funciona bem neste volume e é o plano B.
- **Reprodutibilidade:** os vetores devem ser gerados por um script versionado e documentado em `docs/COMO_FAZER.md`,
  para qualquer pessoa conseguir refazer sem o Claude.
