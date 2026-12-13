---
description: Inicia uma etapa do roadmap. Lê o contexto, explica o plano e espera a aprovação do Jean antes de executar.
argument-hint: <número da etapa>
---

Inicie a **Etapa $ARGUMENTS** do `docs/ROADMAP.md`. Siga estes passos na ordem:

1. **Número da etapa:** se `$ARGUMENTS` estiver vazio ou não for um número de etapa que existe no roadmap,
   pare e pergunte ao Jean qual etapa ele quer iniciar.
2. **Contexto:** leia o `CLAUDE.md` e o `docs/ROADMAP.md`. Leia só esses dois e os arquivos que a etapa citar
   (por exemplo, a skill indicada no item). Não abra pastas inteiras.
3. **Pré-requisitos:** confira se as etapas anteriores estão marcadas como concluídas. Se alguma não estiver,
   avise o Jean e pergunte se deve seguir mesmo assim.
4. **Plano:** apresente o plano da etapa em português, assim:
   - **Objetivo:** o que a etapa entrega, em 1 ou 2 frases.
   - **Passos:** cada item do checklist em passos pequenos, na ordem. Para cada passo, diga o que será feito,
     os comandos ou arquivos envolvidos e por que é feito assim.
   - **Conceitos novos:** os conceitos que o Jean vai aprender, cada um com uma explicação curta.
   - **Decisões de design:** escolhas que ficam com o Jean, com 2 ou 3 opções e os prós e contras de cada uma.
   - **Arquivos:** os arquivos que serão criados ou alterados.
   - **Como saber que terminou:** o que deve funcionar no fim (comando e saída esperada).
5. **Espere a aprovação.** Termine perguntando se o Jean aprova o plano ou quer mudar algo.
   **Não crie, altere ou execute nada antes da aprovação explícita.** Se ele pedir mudanças, ajuste o plano e pergunte de novo.
6. **Execução (só depois de aprovado):** siga as regras do `CLAUDE.md`. Faça um passo por vez, mostre os comandos,
   faça commits em Conventional Commits a cada unidade de trabalho e marque os itens do checklist conforme forem concluídos.
   **Kanban:** ao começar **cada item** (um de cada vez, nunca a etapa inteira), mova a issue dele para Fazendo.
   Ache o número com `gh issue list --milestone "<título da etapa no roadmap>"` e rode
   `bash scripts/github/mover_issue.sh <número> "Fazendo"`, na raiz do repositório.
   Não feche issues aqui: quem fecha é o `/fechar-etapa`, depois do push.
   Ao terminar, lembre o Jean de rodar `/fechar-etapa`.
