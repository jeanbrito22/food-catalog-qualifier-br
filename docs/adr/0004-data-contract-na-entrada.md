# ADR 0004: data contract na entrada dos itens das lojas

Data: 2026-12-13

## Contexto

Os itens das lojas vêm de fora do projeto. Um arquivo com coluna faltando, tipo errado ou chave vazia quebraria o
pipeline no meio, ou pior, passaria com dado corrompido (um EAN gravado como número perde os zeros à esquerda).
Os testes do dbt só conferem o que o dbt já leu.

## Decisão

1. **Contrato no padrão ODCS** em `contracts/store_items.odcs.yaml`, verificado pela Data Contract CLI antes do dbt.
2. **Só barra o que impede o processamento.** EAN errado, marca vazia e duplicados passam, porque tratar isso é
   trabalho da silver.
3. **Tipos são conferidos por uma regra SQL dentro do contrato**, que lê o tipo original do Parquet.
   A CLI (1.2.12) converte o Parquet para os tipos declarados antes de checar, então a checagem nativa de tipos
   aparece como `warning` ("not supported yet").
4. **A CLI fica no mesmo `.venv`** do dbt: a instalação não mudou a versão do dbt nem do DuckDB.

## Alternativas

- **Aceitar o limite da CLI:** só reprovaria o que não converte; EAN como número e preço como texto passariam.
- **Script Python à parte:** controle total, mas mais código e um segundo comando.
- **Só testes do dbt:** nada a instalar, mas sem um acordo de formato separado do pipeline.

## Consequências

- O caminho do Parquet aparece duas vezes no contrato (`servers.path` e a regra SQL).
- Coluna nova exige atualizar o contrato e, se o tipo importar, a regra SQL.
- A regra SQL diz quantas colunas vieram erradas, não quais.
- Os 8 `warning` de tipo continuam na saída; o que vale é o código de saída (0 aprovado, 1 reprovado).
