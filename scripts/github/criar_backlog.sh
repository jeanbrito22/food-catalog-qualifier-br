#!/usr/bin/env bash
# Espelha o docs/ROADMAP.md no GitHub: um milestone por etapa e uma issue por item.
# Uso (na raiz do repositório): bash scripts/github/criar_backlog.sh
#
# Pode rodar de novo: o que já existe é reconhecido pelo título e não é duplicado.
# Um item marcado [x] tem a issue fechada, citando a tag da etapa.
set -euo pipefail

OWNER=jeanbrito22
PROJECT=1
ROADMAP=docs/ROADMAP.md
HERE=$(dirname "$0")

# Quadro lido uma vez só: quem já está nele não volta para "A fazer" numa segunda execução.
on_board=$(gh project item-list "$PROJECT" --owner "$OWNER" --limit 500 --format json --jq '.items[].content.number')

milestone=""
stage=""

# O descritor 3 deixa a entrada padrão livre, para nenhum comando do laço "engolir" o ROADMAP.
while IFS= read -r line <&3; do
    line=${line%$'\r'}

    if [[ $line =~ ^##\ (Etapa\ ([0-9]+).*)$ ]]; then
        milestone=${BASH_REMATCH[1]}
        stage=${BASH_REMATCH[2]}
        # "gh api" porque o gh não tem comando para milestones.
        if ! gh api "repos/{owner}/{repo}/milestones?state=all&per_page=100" --jq '.[].title' | grep -Fxq -- "$milestone"; then
            gh api "repos/{owner}/{repo}/milestones" -f title="$milestone" --silent
            echo "Milestone criado: $milestone"
        fi

    elif [[ $milestone && $line =~ ^-\ \[([ x])\]\ (.+)$ ]]; then
        done_mark=${BASH_REMATCH[1]}
        title=${BASH_REMATCH[2]}

        found=$(gh issue list --state all --milestone "$milestone" --limit 100 --json number,title,state \
            --jq '.[] | [.number, .state, .title] | @tsv' | awk -F'\t' -v t="$title" '$3 == t { print $1, $2 }')

        if [[ $found ]]; then
            read -r number state <<< "$found"
        else
            url=$(gh issue create --title "$title" --milestone "$milestone" \
                --body "Item da Etapa $stage em docs/ROADMAP.md.")
            number=${url##*/}
            state=OPEN
            echo "Issue criada: #$number $title"
        fi

        if [[ $done_mark == x && $state == OPEN ]]; then
            commit=$(git rev-list -n 1 --abbrev-commit "etapa-$stage")
            gh issue close "$number" --reason completed --comment "Concluído na tag etapa-$stage (commit $commit)."
            bash "$HERE/mover_issue.sh" "$number" "Feito"
        elif ! grep -qx "$number" <<< "$on_board"; then
            if [[ $done_mark == x ]]; then
                bash "$HERE/mover_issue.sh" "$number" "Feito"
            else
                bash "$HERE/mover_issue.sh" "$number" "A fazer"
            fi
        fi
    fi
done 3< "$ROADMAP"

# Fecha os milestones que têm issues e nenhuma aberta.
gh api "repos/{owner}/{repo}/milestones?state=open&per_page=100" \
    --jq '.[] | select(.open_issues == 0 and .closed_issues > 0) | .number' |
    while read -r number; do
        gh api --method PATCH "repos/{owner}/{repo}/milestones/$number" -f state=closed --silent
        echo "Milestone $number fechado"
    done
