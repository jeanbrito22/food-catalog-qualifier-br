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
