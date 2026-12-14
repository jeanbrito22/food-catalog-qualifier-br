# Diário de aprendizado

Uma entrada por sessão: data, o que foi feito, conceitos novos (explicados em uma ou duas frases) e dúvidas que ficaram.

---

## 2026-12-12 — Etapa 0 (fundação) e começo da Etapa 1

**O que foi feito**
- Ambiente Python com `requirements.txt` e projeto dbt em `catalog/`, com `profiles.yml` versionado (ADR 0002).
- Baixei 2000 produtos brasileiros do Open Food Facts em Parquet, usando um token do Hugging Face para fugir do HTTP 429.
- Declarei o Parquet como source e criei o `stg_open_food_facts__produtos` (staging, sem regra de negócio).
- Camadas por pasta (`staging`, `intermediate`, `marts`) e por tag (`silver`, `gold`). Embeddings entram no funil de match (ADR 0001).
- Configurei o sqlfluff (`catalog/.sqlfluff`).
- Criei o primeiro diagrama de arquitetura e fechei a Etapa 0.

**Conceitos novos**
- **Ambiente virtual:** pasta com o Python e os pacotes só deste projeto; ativar faz o terminal usar ela.
- **`dbt_project.yml` × `profiles.yml`:** o primeiro diz o que o projeto é; o segundo diz onde ele roda (o banco).
- **Source:** declaração de uma tabela ou arquivo que o dbt não cria. Aqui o Parquet é lido direto, sem cópia (`external_location`).
- **Staging:** camada que só renomeia, tipa e escolhe o idioma. Qualquer decisão de negócio (deduplicar, descartar) fica na `intermediate`.
- **Tag de camada:** `dbt build --select tag:silver` roda a camada inteira, sem depender do nome das pastas.
- **Rate limit (HTTP 429):** o servidor limita quantas leituras anônimas aceita; o token eleva o limite.
- **`.drawio.svg`:** um arquivo só, que é imagem no GitHub e diagrama editável no draw.io.
- **Tag do Git:** um nome fixo para um commit; `git checkout etapa-0` volta o projeto a esse ponto.
- **YAML 1.1:** `off`, `on`, `yes` e `no` viram booleanos. Um nome de source `off` quebrou o parse.

**Dúvidas que ficaram**
- Por que o hook de commit automático não disparou nesta sessão? Suspeita: a sessão do Claude Code começou em outra pasta. Depois ele disparou (commit `e1656cc`).
- 34% dos produtos não têm nome em português. O que fazer com eles na `intermediate`: fallback ou descartar?

## 2026-12-13 — Etapa 1 (dados de entrada)

**O que foi feito**
- Sorteei 200 produtos do gabarito e o sortimento de 10 lojas, com semente fixa.
- Gerei nome, marca e quantidade de 1.368 itens com o `claude -p` (modelo `haiku`), com o resultado versionado.
- Acrescentei a bagunça em Python (EAN ausente ou errado, maiúsculas, erro de digitação, marca vazia, atraso, duplicados).
- Separei a resposta certa em `store_items_truth.parquet` e congelei a amostra do Open Food Facts em `data/seeds/` (ADR 0003).
- Testei `missing_ean: 0.50` e voltei para 0.30.

**Conceitos novos**
- **Ground truth (gabarito):** a resposta certa, usada só para medir o resultado.
- **Vazamento de dados:** o pipeline enxergar a resposta e a precisão medida ficar falsamente alta.
- **Semente aleatória:** permite repetir um sorteio, desde que a entrada e a ordem sejam as mesmas.
- **Dígito verificador do EAN:** trocar um único dígito de um EAN-13 válido sempre o invalida.
- **LLM e reprodutibilidade:** a resposta muda a cada chamada, então o que se reproduz é o arquivo salvo.
- **System prompt × entrada:** as instruções fixas ficam separadas dos dados de cada chamada.
- **JSON Lines (`.jsonl`):** um objeto por linha; dá para acrescentar sem reescrever o arquivo.
- **PATH:** lista de pastas onde o terminal procura os programas.

**Dúvidas que ficaram**
- 290 nomes (21%) saíram iguais ao original. Vale um prompt mais agressivo se o match da Etapa 4 ficar fácil demais?

## 2026-12-13 — Etapa 2 (bronze e staging)

**O que foi feito**
- Data contract dos itens das lojas (ODCS), verificado pela Data Contract CLI (ADR 0004).
- Source `lojas` e o modelo `stg_lojas__itens`, um só para as 10 lojas.
- Freshness em `updated_at` (aviso em 24h, erro em 48h). Com dados de 01/12, deu `ERROR STALE`, como esperado.
- Testei o contrato com arquivos quebrados e descobri que ele deixava passar tipos errados; resolvi com uma regra SQL.

**Conceitos novos**
- **Data contract:** acordo escrito sobre o formato dos dados, verificado antes de o pipeline ler.
- **ODCS:** padrão aberto em YAML para escrever o contrato.
- **Contrato × teste dbt:** o contrato barra a entrada; o teste confere o que o dbt construiu.
- **Conversão de tipo (cast):** transformar o valor para outro tipo. Se a ferramenta converte antes de checar, esconde o erro.
- **Teste negativo:** quebrar o dado de propósito para provar que a checagem reprova. Um "passou" sozinho não prova isso.
- **Source freshness:** mede a idade do dado mais recente.
- **Código de saída:** número que o comando devolve (0 = sucesso); é o que a CI olha.

**Dúvidas que ficaram**
- Como manter o freshness na CI, se os dados gerados envelhecem? Decidir na Etapa 7.

## 2026-12-13 — Kanban no GitHub (antes da Etapa 3)

**O que foi feito**
- Project ligado ao repositório, com as colunas A fazer, Fazendo e Feito.
- 8 milestones e 34 issues a partir do ROADMAP; 13 já concluídas, fechadas com a tag e o commit.
- Scripts `criar_backlog.sh` e `mover_issue.sh`; `/iniciar-etapa` e `/fechar-etapa` atualizados.

**Conceitos novos**
- **Issue:** uma tarefa registrada no repositório.
- **Milestone:** grupo de issues com progresso próprio (aqui, uma etapa).
- **Project:** quadro que organiza issues; o campo `Status` define a coluna.
- **API REST e GraphQL:** quando o `gh` não tem comando, `gh api` chama a API direto.
- **Idempotência:** rodar o script de novo não duplica nada.

## 2026-12-13 — Etapa 3 (silver)

**O que foi feito**
- Macros de texto, quantidade e dígito verificador; deduplicação; limpeza das lojas e do Open Food Facts.
- Resultado: 1.368 itens; EAN válido em 917, ausente em 410, inválido em 41; quantidade lida em 97%.

**Conceitos novos**
- **Macro:** função em Jinja que gera SQL; a regra fica em um lugar só.
- **Função de janela (`row_number`):** numera linhas dentro de um grupo sem juntá-las.
- **Unit test × data test:** o primeiro testa a lógica com dados inventados; o segundo, os dados reais.
- **Teste singular:** um `select` que devolve as linhas erradas; zero linhas significa que passou.
- **GTIN:** família de códigos de barras (8 a 14 dígitos) da qual o EAN faz parte.

**Dúvidas que ficaram**
- Vale ler `oz` e quantidades compostas? Medir na Etapa 4 se isso atrapalha o match.

## 2026-12-13 — Etapa 4 (gold), primeira parte

**O que foi feito**
- `dim_produto_canonico` (1.760 produtos) e os dois primeiros degraus do funil: código de barras e texto (ADRs 0007 e 0008).
- `scripts/render_diagram.py` para redesenhar o diagrama e `scripts/avaliar_match.py` para medir o match.
- Resultado: 92,1% dos itens casados, com 98,7% de precisão.

**Conceitos novos**
- **Chave substituta:** ID criado pelo projeto; o hash do código não muda quando a tabela é reconstruída.
- **Jaccard de palavras:** palavras em comum divididas pelo total de palavras distintas dos dois nomes.
- **Blocking:** descartar candidatos impossíveis (quantidade diferente) antes de comparar.
- **Precisão × cobertura:** quantos matches estão certos × quantos itens ganharam match.
- **Calibração em separado:** escolher o limiar numa parte dos produtos e conferir na outra.

**Dúvidas que ficaram**
- Que informação desempata os 54 itens: marca ou embeddings?

## 2026-12-14 — Etapa 4 (gold), embeddings e tabelas finais

**O que foi feito**
- Embeddings locais, match por vetor calibrado (ADR 0009), mapeamento versionado, fato e contratos.
- Embeddings ficam no funil, marcados como confiança baixa. O `vss` ficou para o fim da etapa.

**Conceitos novos**
- **Embedding e cosseno:** o nome vira um vetor, e o cosseno mede a proximidade entre dois.
- **Margem:** distância entre o primeiro e o segundo colocado; pequena significa dúvida.
- **Snapshot (SCD tipo 2):** guarda as versões de uma linha com o período de validade.
- **Contrato de modelo:** colunas e tipos declarados e conferidos na construção da tabela.

**Dúvidas que ficaram**
- Como revisar os matches de confiança baixa e gravar a correção como `manual`?

**Resultado da avaliação**
- Funil: 94,4% dos itens casados, com 98,2% de precisão (98,5% na metade de teste).
- Sozinho, o texto cobre mais que os embeddings (79% × 60%), com precisão parecida; juntos se complementam.

**Experimento com o vss**
- O índice achou o vizinho exato em 99,6% dos itens e reduziu o tempo de 12,8 s para cerca de 7 s (ADR 0010).
- **Índice HNSW:** busca aproximada de vizinhos; como o filtro vem depois, é preciso pedir mais de um vizinho.

**Fechamento da etapa**
- Builds parciais falhavam num banco novo por causa de testes de tabelas fora da seleção; resolvido com
  `indirect_selection: cautious`.
- **Seleção indireta:** regra do dbt para decidir quais testes entram num build parcial.

