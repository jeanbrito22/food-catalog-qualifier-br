---
name: architecture-diagram
description: Como criar e atualizar os diagramas de arquitetura do projeto no draw.io (diagrams.net), em arquivos .drawio.svg editáveis que também aparecem no README do GitHub. Use ao final de cada etapa do roadmap, quando a arquitetura mudar ou quando o Jean pedir um desenho.
---

# Diagramas de arquitetura (draw.io)

O Jean entende melhor uma arquitetura quando vê o desenho. Os diagramas são parte da documentação,
não enfeite: cada etapa concluída deve deixar o diagrama atualizado.

## Formato: `.drawio.svg`

Salve os diagramas como **`docs/diagrams/<nome>.drawio.svg`**. Esse formato é, ao mesmo tempo:
- uma imagem SVG que o GitHub mostra direto no README;
- um arquivo editável no draw.io (o XML do diagrama vai embutido dentro do SVG).

Assim não existe "imagem desatualizada": editou, a imagem do README muda junto.

Como o Jean edita:
- **No VS Code:** extensão "Draw.io Integration" (autor: Henning Dieterichs). Abrir o arquivo `.drawio.svg` abre o editor visual.
- **No navegador:** app.diagrams.net → Arquivo → Abrir do dispositivo.

Como mostrar no README:
```markdown
![Arquitetura](docs/diagrams/arquitetura.drawio.svg)
```

## Diagramas do projeto

| Arquivo | O que mostra | Quando atualizar |
| --- | --- | --- |
| `arquitetura.drawio.svg` | Visão geral: fontes → bronze → silver → gold → camada semântica → agente | A cada etapa concluída |
| `funil-match.drawio.svg` | Funil de match: EAN exato → similaridade → LLM → revisão manual | Etapa 4 |
| `modelo-gold.drawio.svg` | Modelo de dados: dim_produto_canonico, map_item_loja_produto, fct_itens_loja e chaves | Etapa 4 |
| `fluxo-agente.drawio.svg` | Pergunta → escolha da métrica → MetricFlow → resposta | Etapa 6 |

## Padrões visuais

- **Direção:** da esquerda para a direita (origem à esquerda, consumo à direita).
- **Cores por camada:** bronze `#CD7F32`, silver `#C0C0C0`, gold `#FFD700`, semântica `#6C8EBF`, agente `#82B366`, fontes externas `#F5F5F5`.
- **Uma caixa por modelo ou componente**, com o nome real (`stg_store_items`, não "staging").
- **Setas com rótulo** quando a transformação não for óbvia (ex.: "dedup por store_item_id").
- **Legenda** no canto, explicando as cores.
- **Etapas ainda não construídas:** caixa tracejada, para o diagrama mostrar o plano e o que já existe.

## Como gerar

1. Antes de desenhar, liste em texto os componentes e as setas e confirme com o Jean.
2. Escreva o XML do draw.io (`mxGraphModel`) e salve como `.drawio.svg`.
   Se gerar o SVG com XML embutido der problema, salve como `.drawio` e peça ao Jean para abrir no draw.io
   e exportar como SVG editável (Arquivo → Exportar como → SVG, marcando "Incluir cópia do diagrama").
3. Peça ao Jean para abrir o arquivo e conferir se o desenho bate com o código.
4. Explique o diagrama em 3 a 5 frases logo abaixo da imagem no README ou no `COMO_FAZER.md`.

## Alternativa rápida: Mermaid

Para rascunhos durante uma conversa, use um bloco ```mermaid (o GitHub renderiza sozinho).
O diagrama oficial do projeto continua sendo o do draw.io.

## Checklist

- [ ] Diagrama em `docs/diagrams/` no formato `.drawio.svg`
- [ ] Nomes iguais aos dos modelos dbt
- [ ] Partes não construídas tracejadas
- [ ] Legenda de cores
- [ ] Explicação curta em texto junto da imagem
