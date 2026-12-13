# 0005 — Kanban no GitHub Projects, espelhando o ROADMAP

## Contexto
Queremos acompanhar o andamento num quadro (A fazer, Fazendo, Feito) sem perder o `docs/ROADMAP.md`,
que é o que o Claude lê no começo de cada etapa.

## Decisão
- O ROADMAP é a fonte; milestones e issues o espelham (`scripts/github/criar_backlog.sh`).
- Uma issue vai para Fazendo quando o item começa, uma de cada vez.
- Issues só fecham no `/fechar-etapa`, depois do push, citando a tag e o commit da etapa.

## Alternativas
- Issues como fonte e ROADMAP como link: sem duplicação, mas o histórico sairia do git.
- Mover a etapa inteira para Fazendo: mais simples, mas o quadro deixaria de mostrar o trabalho atual.
- Criar tudo à mão no site: não dá para refazer com os mesmos passos.

## Consequências
- É preciso manter os dois em dia; o título do item é a ligação entre eles.
- Um item já pronto continua em Fazendo até o fechamento da etapa.
