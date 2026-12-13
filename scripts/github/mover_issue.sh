#!/usr/bin/env bash
# Uso: bash scripts/github/mover_issue.sh <número da issue> "<A fazer|Fazendo|Feito>"
set -euo pipefail

NUMBER=$1
STATUS=$2
OWNER=jeanbrito22
REPO=food-catalog-qualifier-br
PROJECT=1

# A API do Projects só aceita IDs internos. Buscamos pelo nome a cada vez para o script
# continuar valendo se as colunas forem recriadas (os IDs mudam, os nomes não).
project_id=$(gh project view "$PROJECT" --owner "$OWNER" --format json --jq .id)
read -r field_id option_id < <(gh project field-list "$PROJECT" --owner "$OWNER" --format json \
    --jq ".fields[] | select(.name==\"Status\") | .id as \$field | .options[] | select(.name==\"$STATUS\") | \$field + \" \" + .id")

# item-add devolve o item que já existe quando a issue está no quadro, então serve para "achar ou criar".
item_id=$(gh project item-add "$PROJECT" --owner "$OWNER" \
    --url "https://github.com/$OWNER/$REPO/issues/$NUMBER" --format json --jq .id)

gh project item-edit --id "$item_id" --project-id "$project_id" \
    --field-id "$field_id" --single-select-option-id "$option_id" > /dev/null

echo "Issue #$NUMBER -> $STATUS"
