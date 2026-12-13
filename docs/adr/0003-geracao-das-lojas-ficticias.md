# ADR 0003: geração das lojas fictícias

Data: 2026-12-13

## Contexto

Precisamos de itens de loja mal cadastrados em que a resposta certa seja conhecida, para medir o match.
Outra pessoa (ou o Jean em outra máquina) precisa conseguir obter os mesmos dados.

## Decisão

1. **O texto vem de um LLM**, chamado por `claude -p` com o modelo `haiku`.
2. **O resto é regra em Python** com semente fixa: EAN, preço, datas, duplicados e ruído com percentual.
3. **As respostas do LLM são versionadas** em `data/seeds/store_llm_names.jsonl`.
4. **A amostra do Open Food Facts também**, como cópia congelada em `data/seeds/off_brasil.parquet`,
   restaurada para `data/raw/` antes de usar.
5. **A resposta certa fica em arquivo separado** (`store_items_truth.parquet`), em Parquet como os itens.
6. **Sortimento parcial:** cada loja vende de 40% a 80% dos 200 produtos.

## Alternativas

- **Só regras em Python:** grátis e determinístico, mas menos variado.
- **Modelo local (Ollama):** sem custo, mas a máquina só tem CPU e vídeo integrado.
- **API com chave:** comum em projetos reais, mas é cobrada à parte da assinatura.
- **`truth_code` no mesmo arquivo:** mais simples, com risco de o pipeline usar a resposta.
- **Não versionar os dados:** repositório menor, mas outro download ou outra chamada mudaria os resultados.

## Consequências

- Reproduzir não exige chamar o LLM nem baixar a base.
- Gerar os nomes de novo exige o Claude Code logado e produz textos diferentes.
- O repositório passa a redistribuir dados ODbL, então precisa citar a fonte e a licença.
- Trocar os produtos ou o sortimento obriga a gerar os nomes que faltarem.
