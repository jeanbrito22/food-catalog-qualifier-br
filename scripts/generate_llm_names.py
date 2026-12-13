"""Pede ao Claude (claude -p) o nome, a marca e a quantidade de cada produto do jeito de cada loja.

Uso (na raiz do repositório, com o .venv ativado):
    python scripts/generate_llm_names.py --test   # uma chamada pequena, só mostra, não grava
    python scripts/generate_llm_names.py          # gera tudo e grava em data/seeds/

A saída é versionada no git porque o LLM responde diferente a cada chamada: é o arquivo salvo, e não
uma nova chamada, que torna os dados reproduzíveis. Se a execução parar no meio, rodar de novo
continua de onde parou.
"""

import argparse
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from generate_store_items import build_assortments, load_config, load_products, select_products

PROMPT_PATH = Path("scripts/prompts/store_names.md")
OUTPUT_PATH = Path("data/seeds/store_llm_names.jsonl")
RAW_FIELDS = ("raw_name", "raw_brand", "raw_quantity")


def find_claude() -> str:
    # O instalador nem sempre põe a pasta no PATH, então tentamos também o local padrão.
    fallback = Path.home() / ".local" / "bin" / "claude.exe"
    found = shutil.which("claude") or (str(fallback) if fallback.exists() else None)
    if not found:
        raise SystemExit("Comando 'claude' não encontrado. Veja docs/COMO_FAZER.md.")
    return found


def pending_products(config: dict) -> list[dict]:
    """Produtos sorteados, cada um com as lojas que ainda não têm texto salvo."""
    done = set()
    if OUTPUT_PATH.exists():
        for line in OUTPUT_PATH.read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            done.add((row["code"], row["store_id"]))

    selected = select_products(load_products(), config)
    assortments = build_assortments(selected, config)
    stores_by_code: dict[str, list[str]] = {}
    for store_id, items in assortments.items():
        for item in items:
            if (item["code"], store_id) not in done:
                stores_by_code.setdefault(item["code"], []).append(store_id)

    return [{**p, "stores": stores_by_code[p["code"]]} for p in selected if p["code"] in stores_by_code]


def ask_claude(claude: str, model: str, batch: list[dict]) -> str:
    # O EAN não vai para o modelo: um número curto basta para casar a resposta com o produto.
    payload = [
        {"id": i, "name": p["name"], "brand": p["brand"], "quantity": p["quantity"], "stores": p["stores"]}
        for i, p in enumerate(batch, start=1)
    ]
    # --safe-mode ignora CLAUDE.md e hooks do projeto, e --tools "" tira as ferramentas: aqui o
    # Claude só transforma texto. O cwd temporário evita que ele enxergue o repositório.
    command = [
        claude, "-p", "--model", model, "--safe-mode", "--tools", "",
        "--no-session-persistence", "--system-prompt", PROMPT_PATH.read_text(encoding="utf-8"),
    ]
    with tempfile.TemporaryDirectory() as workdir:
        result = subprocess.run(
            command, input=json.dumps(payload, ensure_ascii=False), capture_output=True,
            text=True, encoding="utf-8", cwd=workdir, timeout=600,
        )
    if result.returncode != 0:
        raise SystemExit(f"claude falhou: {(result.stderr or result.stdout)[:500]}")
    return result.stdout


def parse_answer(answer: str, batch: list[dict]) -> list[dict]:
    """Valida a resposta inteira antes de aceitar: um lote incompleto não é gravado."""
    start, end = answer.find("["), answer.rfind("]")
    if start < 0 or end < 0:
        raise ValueError("a resposta não tem um array JSON")
    answers = {(a["id"], a["store"]): a for a in json.loads(answer[start : end + 1])}

    rows = []
    for i, product in enumerate(batch, start=1):
        for store_id in product["stores"]:
            found = answers.get((i, store_id))
            if not found or not all(isinstance(found.get(f), str) and found[f].strip() for f in RAW_FIELDS):
                raise ValueError(f"item ausente ou incompleto: id {i}, {store_id}")
            rows.append(
                {
                    "code": product["code"],
                    "store_id": store_id,
                    "source_name": product["name"],
                    "source_brand": product["brand"],
                    "source_quantity": product["quantity"],
                    **{field: found[field].strip() for field in RAW_FIELDS},
                }
            )
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--test", action="store_true", help="3 produtos, só mostra, não grava")
    args = parser.parse_args()

    config = load_config()
    claude = find_claude()
    products = pending_products(config)
    size = 3 if args.test else config["llm"]["products_per_call"]
    batches = [products[i : i + size] for i in range(0, len(products), size)]
    if args.test:
        batches = batches[:1]

    print(f"Chamadas a fazer: {len(batches)}")
    for number, batch in enumerate(batches, start=1):
        for attempt in (1, 2):
            try:
                rows = parse_answer(ask_claude(claude, config["llm"]["model"], batch), batch)
                break
            except (ValueError, KeyError, TypeError) as error:
                if attempt == 2:
                    raise SystemExit(f"Lote {number} falhou duas vezes: {error}") from error
                print(f"Lote {number}: resposta inválida ({error}); tentando de novo.")

        if args.test:
            for row in rows:
                print(json.dumps(row, ensure_ascii=False))
        else:
            OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
            with OUTPUT_PATH.open("a", encoding="utf-8", newline="\n") as file:
                file.writelines(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)
            print(f"Lote {number}/{len(batches)}: {len(rows)} itens salvos")


if __name__ == "__main__":
    main()
