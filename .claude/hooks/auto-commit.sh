#!/usr/bin/env bash
# Hook "Stop" do Claude Code: roda sozinho toda vez que o Claude termina uma resposta.
# Objetivo: nunca perder trabalho. Se houver arquivos alterados, cria um commit de checkpoint local.
# Não faz push: o push acontece só ao fechar uma etapa, com o comando /fechar-etapa.
#
# Para voltar a uma versão anterior:
#   git log --oneline          (lista os commits)
#   git show <hash>            (vê o que mudou num commit)
#   git checkout <hash> -- <arquivo>   (recupera um arquivo como estava)
#   git checkout etapa-2       (vê o projeto inteiro como estava ao fim da etapa 2)

set -euo pipefail

# Só age dentro de um repositório git
git rev-parse --is-inside-work-tree >/dev/null 2>&1 || exit 0

# Nada mudou? Não faz nada.
if [ -z "$(git status --porcelain)" ]; then
  exit 0
fi

git add -A

# Segurança extra: nunca commitar o .env, mesmo que o .gitignore falhe
git reset -q -- .env 2>/dev/null || true

# Se depois disso não sobrou nada para commitar, sai
if git diff --cached --quiet; then
  exit 0
fi

ARQUIVOS=$(git diff --cached --name-only | head -5 | tr '\n' ' ')
git commit -q -m "chore(checkpoint): alterações automáticas" -m "Arquivos: ${ARQUIVOS}" || true

exit 0
