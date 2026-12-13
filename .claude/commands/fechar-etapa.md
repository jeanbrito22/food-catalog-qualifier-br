---
description: Fecha a etapa atual do roadmap: revisa, documenta, atualiza o diagrama, faz commit, cria tag e push.
---

Feche a etapa atual do `docs/ROADMAP.md`, seguindo estes passos na ordem e explicando cada um ao Jean:

1. **Verificação:** entre em `catalog/` (`cd catalog`) e rode `dbt build` (se já existir projeto dbt) e `sqlfluff lint models/`. Se algo falhar, pare e mostre o erro.
2. **Checklist:** marque os itens concluídos da etapa no `docs/ROADMAP.md`. Se faltar algum, liste e pergunte se deve fechar mesmo assim.
3. **Documentação:** confira se `docs/COMO_FAZER.md` tem o passo a passo reproduzível da etapa e se `docs/DIARIO.md` tem a entrada da sessão. Complete o que faltar.
4. **Diagrama:** use a skill `architecture-diagram` para atualizar `docs/diagrams/arquitetura.drawio.svg`.
   Depois, na raiz do repositório, rode `python scripts/render_diagram.py` (Python do `.venv`), que redesenha
   a imagem a partir do XML embutido.
5. **Commit da etapa:** junte o trabalho num commit com mensagem no padrão Conventional Commits,
   por exemplo `feat(etapa-2): camada bronze com sources e testes de freshness`, com um corpo resumindo o que foi feito.
6. **Tag:** crie a tag `etapa-N` (N = número da etapa), para o Jean poder voltar a esse ponto com `git checkout etapa-N`.
7. **Push:** mostre ao Jean os comandos e, com a confirmação dele, rode `git push` e `git push --tags`.
8. **Kanban:** só depois do push, para a tag citada já existir no GitHub, rode na raiz do repositório
   `bash scripts/github/criar_backlog.sh`. Ele fecha as issues dos itens marcados `[x]` (citando a tag e o commit),
   move para Feito e fecha o milestone sem issues abertas. Se o push não foi feito, não rode.
   Item que ficou por fazer continua aberto: volte-o para A fazer com
   `bash scripts/github/mover_issue.sh <número> "A fazer"`.
9. **Resumo final:** em 5 linhas, o que foi construído, o conceito mais importante aprendido e qual é a próxima etapa.
   Sugira ao Jean rodar `/clear` antes de começar a próxima etapa, para economizar tokens.
