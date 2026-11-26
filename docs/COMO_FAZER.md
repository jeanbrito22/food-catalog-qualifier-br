# Como fazer (passo a passo reproduzível)

Este arquivo deve permitir refazer o projeto do zero **sem ajuda de IA**.
Cada etapa do roadmap ganha uma seção com: pré-requisitos, comandos na ordem, saída esperada e erros comuns.

## Etapa 0 — Fundação

### Ambiente Python

**Pré-requisitos:** Python 3.11 ou mais novo e Git. Comandos em PowerShell, na raiz do repositório.

```powershell
python -m venv .venv                          # cria o ambiente virtual (pule se a pasta já existir)
.venv\Scripts\activate                        # ativa; o prompt passa a mostrar (.venv)
python -m pip install -r requirements.txt     # instala as dependências do projeto
python -m pip check                           # confere conflitos
dbt --version                                 # confere o dbt e o adaptador
```

No Git Bash, a ativação é `source .venv/Scripts/activate`.

**Saída esperada:** `No broken requirements found.` e, no `dbt --version`, `dbt-core` 1.x com o plugin `duckdb`.

**Erros comuns:**
- `a execução de scripts foi desabilitada` ao ativar: rode `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.
- `dbt` não reconhecido: o ambiente virtual não está ativado.
- Aviso de que existe o dbt v2: pode ignorar, o projeto usa o dbt Core v1 (faixa no `requirements.txt`).
