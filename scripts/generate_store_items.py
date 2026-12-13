"""Gera os itens "mal cadastrados" de lojas fictícias, com a resposta certa em arquivo separado.

Uso (na raiz do repositório, com o .venv ativado):
    python scripts/generate_store_items.py

Entrada: data/seeds/store_llm_names.jsonl (texto escrito pelo LLM, um item por produto e loja) e
scripts/config/store_items.yml. Saída: data/raw/store_items.parquet (o pipeline lê) e
data/raw/store_items_truth.parquet (só a avaliação lê).

Bagunça aplicada aqui, sobre o texto do LLM:
- maiúsculas sem acento: como em sistemas antigos de caixa;
- erro de digitação: duas letras vizinhas trocadas ("Coca" vira "Coac");
- marca vazia;
- EAN ausente, ou com um dígito trocado (falha no dígito verificador);
- preço inventado, que varia um pouco de loja para loja;
- updated_at dentro do dia da carga, ou atrasado em alguns dias;
- duplicados: o mesmo item duas vezes, com updated_at e preço diferentes.

As funções de seleção de produtos e sortimento são usadas por scripts/generate_llm_names.py.
"""

import json
import random
import unicodedata
from datetime import datetime, timedelta
from pathlib import Path

import duckdb
import yaml

CONFIG_PATH = Path("scripts/config/store_items.yml")
SOURCE_PATH = Path("data/raw/off_brasil.parquet")
NAMES_PATH = Path("data/seeds/store_llm_names.jsonl")
ITEMS_PATH = Path("data/raw/store_items.parquet")
TRUTH_PATH = Path("data/raw/store_items_truth.parquet")

ITEM_COLUMNS = {
    "store_id": "varchar",
    "store_item_id": "varchar",
    "raw_name": "varchar",
    "raw_brand": "varchar",
    "raw_quantity": "varchar",
    "raw_ean": "varchar",
    "price": "decimal(10, 2)",
    "updated_at": "timestamp",
}
TRUTH_COLUMNS = {"store_id": "varchar", "store_item_id": "varchar", "truth_code": "varchar"}


def load_config(path: Path = CONFIG_PATH) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def stage_rng(seed: int, stage: str) -> random.Random:
    # Um gerador por etapa: mexer no sorteio de uma não muda o resultado das outras.
    return random.Random(f"{seed}:{stage}")


def has_valid_check_digit(ean: str) -> bool:
    # No EAN-13 a soma ponderada (pesos 1 e 3 alternados) dos 13 dígitos é múltipla de 10.
    total = sum(int(digit) * (3 if position % 2 else 1) for position, digit in enumerate(ean))
    return total % 10 == 0


def load_products(source: Path = SOURCE_PATH) -> list[dict]:
    # O gabarito precisa ser confiável: só entra produto com nome, marca, quantidade e EAN-13.
    # O nome segue a mesma regra do staging (português e, sem ele, o idioma principal).
    # O "order by" é o que garante que a mesma semente sorteie sempre os mesmos produtos.
    query = f"""
        with products as (
            select
                code,
                brands as brand,
                quantity,
                coalesce(
                    list_filter(product_name, x -> x.lang = 'pt')[1].text,
                    list_filter(product_name, x -> x.lang = 'main')[1].text
                ) as name
            from '{source.as_posix()}'
        )
        select code, name, brand, quantity
        from products
        where trim(name) <> ''
          and trim(brand) <> ''
          and trim(quantity) <> ''
          and regexp_full_match(code, '[0-9]{{13}}')
        order by code
    """
    cursor = duckdb.connect().execute(query)
    columns = [column[0] for column in cursor.description]
    rows = [dict(zip(columns, row)) for row in cursor.fetchall()]
    return [row for row in rows if has_valid_check_digit(row["code"])]


def select_products(products: list[dict], config: dict) -> list[dict]:
    wanted = config["products"]
    if len(products) < wanted:
        raise SystemExit(f"Só há {len(products)} produtos elegíveis; a configuração pede {wanted}.")
    return stage_rng(config["seed"], "selection").sample(products, wanted)


def build_assortments(products: list[dict], config: dict) -> dict[str, list[dict]]:
    rng = stage_rng(config["seed"], "assortment")
    limits = config["assortment"]
    assortments = {}
    for number in range(1, config["stores"] + 1):
        size = round(len(products) * rng.uniform(limits["min"], limits["max"]))
        assortments[f"store_{number:03d}"] = rng.sample(products, size)
    return assortments


def pick(config: dict, noise: str, total: int) -> list[int]:
    # Sorteamos uma quantidade exata de itens, em vez de uma chance por item: 30% é sempre 30%.
    size = round(total * config["noise"][noise])
    return stage_rng(config["seed"], noise).sample(range(total), size)


def strip_accents_upper(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(char for char in decomposed if not unicodedata.combining(char)).upper()


def add_typo(text: str, rng: random.Random) -> str:
    # Só trocamos letras diferentes entre si, senão o "erro" não mudaria nada.
    positions = [
        i for i in range(len(text) - 1)
        if text[i].isalpha() and text[i + 1].isalpha() and text[i].lower() != text[i + 1].lower()
    ]
    if not positions:
        return text
    i = rng.choice(positions)
    return text[:i] + text[i + 1] + text[i] + text[i + 2 :]


def break_ean(ean: str, rng: random.Random) -> str:
    # Trocar um único dígito de um EAN-13 válido sempre invalida o dígito verificador.
    i = rng.randrange(len(ean))
    digit = rng.choice([d for d in "0123456789" if d != ean[i]])
    return ean[:i] + digit + ean[i + 1 :]


def build_items(names: list[dict], config: dict) -> tuple[list[dict], list[dict]]:
    """Transforma as respostas do LLM em itens de loja e no gabarito correspondente."""
    seed = config["seed"]
    # Ordenar antes de sortear deixa o resultado independente da ordem das linhas no arquivo.
    rows = sorted(names, key=lambda row: (row["store_id"], row["code"]))
    total = len(rows)

    # O código do item na loja não pode acompanhar a ordem do EAN, senão entregaria a resposta.
    order_rng = stage_rng(seed, "item_id")
    order_rng.shuffle(rows)
    rows.sort(key=lambda row: row["store_id"])

    price_rng = stage_rng(seed, "price")
    low, high = config["price"]["min"], config["price"]["max"]
    base_prices = {code: price_rng.uniform(low, high) for code in sorted({row["code"] for row in rows})}

    load = datetime.fromisoformat(config["load_datetime"])
    time_rng = stage_rng(seed, "updated_at")

    items, truth, counters = [], [], {}
    for row in rows:
        store_id = row["store_id"]
        counters[store_id] = counters.get(store_id, 0) + 1
        item_id = f"SKU{counters[store_id]:04d}"
        price = min(high, max(low, base_prices[row["code"]] * price_rng.uniform(0.85, 1.15)))
        items.append(
            {
                "store_id": store_id,
                "store_item_id": item_id,
                "raw_name": row["raw_name"],
                "raw_brand": row["raw_brand"],
                "raw_quantity": row["raw_quantity"],
                "raw_ean": row["code"],
                "price": round(price, 2),
                "updated_at": load - timedelta(seconds=time_rng.randrange(86_400)),
            }
        )
        truth.append({"store_id": store_id, "store_item_id": item_id, "truth_code": row["code"]})

    typo_rng = stage_rng(seed, "typo_position")
    for i in pick(config, "typo", total):
        items[i]["raw_name"] = add_typo(items[i]["raw_name"], typo_rng)

    for i in pick(config, "uppercase_no_accents", total):
        items[i]["raw_name"] = strip_accents_upper(items[i]["raw_name"])
        items[i]["raw_brand"] = strip_accents_upper(items[i]["raw_brand"])

    for i in pick(config, "empty_brand", total):
        items[i]["raw_brand"] = None

    # Um único sorteio para os dois casos de EAN: assim nenhum item cai nos dois.
    ean_rng = stage_rng(seed, "ean")
    missing = round(total * config["noise"]["missing_ean"])
    wrong = round(total * config["noise"]["wrong_ean_digit"])
    affected = ean_rng.sample(range(total), missing + wrong)
    for i in affected[:missing]:
        items[i]["raw_ean"] = None
    for i in affected[missing:]:
        items[i]["raw_ean"] = break_ean(items[i]["raw_ean"], ean_rng)

    late_rng = stage_rng(seed, "late_days")
    max_late = config["late_update_max_days"] * 86_400
    for i in pick(config, "late_update", total):
        items[i]["updated_at"] = load - timedelta(seconds=late_rng.randrange(86_400, max_late))

    # Por último, para a cópia herdar a bagunça. Ela é a versão ANTIGA do item: a deduplicação
    # da silver precisa ficar com a de updated_at mais recente.
    duplicate_rng = stage_rng(seed, "duplicate_values")
    for i in pick(config, "duplicate_item", total):
        items.append(
            {
                **items[i],
                "price": round(items[i]["price"] * duplicate_rng.uniform(0.90, 0.98), 2),
                "updated_at": items[i]["updated_at"] - timedelta(seconds=duplicate_rng.randrange(3_600, 43_200)),
            }
        )

    return items, truth


def write_parquet(rows: list[dict], columns: dict[str, str], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect()
    con.execute(f"create table output ({', '.join(f'{name} {kind}' for name, kind in columns.items())})")
    con.executemany(
        f"insert into output values ({', '.join('?' * len(columns))})",
        [[row[name] for name in columns] for row in rows],
    )
    con.execute(f"copy (select * from output order by all) to '{path.as_posix()}' (format parquet)")


def main() -> None:
    config = load_config()
    if not NAMES_PATH.exists():
        raise SystemExit(f"Falta {NAMES_PATH}. Gere com: python scripts/generate_llm_names.py")
    names = [json.loads(line) for line in NAMES_PATH.read_text(encoding="utf-8").splitlines()]

    items, truth = build_items(names, config)
    write_parquet(items, ITEM_COLUMNS, ITEMS_PATH)
    write_parquet(truth, TRUTH_COLUMNS, TRUTH_PATH)

    total = len(truth)
    code_by_key = {(t["store_id"], t["store_item_id"]): t["truth_code"] for t in truth}
    missing = sum(item["raw_ean"] is None for item in items)
    wrong = sum(
        item["raw_ean"] not in (None, code_by_key[item["store_id"], item["store_item_id"]]) for item in items
    )
    load = datetime.fromisoformat(config["load_datetime"])

    print(f"Lojas: {len({item['store_id'] for item in items})}")
    print(f"Itens distintos: {total} | linhas com duplicados: {len(items)} (+{len(items) - total})")
    print(f"EAN ausente: {missing / len(items):.1%} | EAN errado: {wrong / len(items):.1%}")
    print(f"Marca vazia: {sum(item['raw_brand'] is None for item in items) / len(items):.1%}")
    print(f"Nome em maiúsculas: {sum(item['raw_name'].isupper() for item in items) / len(items):.1%}")
    print(f"Atrasados: {sum(load - item['updated_at'] > timedelta(days=1) for item in items) / len(items):.1%}")
    print(f"Salvo em {ITEMS_PATH} e {TRUTH_PATH}")


if __name__ == "__main__":
    main()
