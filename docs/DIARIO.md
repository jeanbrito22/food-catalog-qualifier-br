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
