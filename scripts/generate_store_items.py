"""Gera os itens "mal cadastrados" de lojas fictícias a partir do gabarito do Open Food Facts.

Uso (na raiz do repositório, com o .venv ativado):
    python scripts/generate_store_items.py

Por enquanto só seleciona os produtos base e o sortimento de cada loja, e mostra um resumo.
As proporções e a semente ficam em scripts/config/store_items.yml.
"""

import random
from pathlib import Path

import duckdb
import yaml

CONFIG_PATH = Path("scripts/config/store_items.yml")
SOURCE_PATH = Path("data/raw/off_brasil.parquet")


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


def main() -> None:
    config = load_config()
    eligible = load_products()
    selected = select_products(eligible, config)
    assortments = build_assortments(selected, config)

    print(f"Elegíveis (com dígito verificador válido): {len(eligible)}")
    print(f"Produtos sorteados: {len(selected)}")
    for store_id, items in assortments.items():
        print(f"  {store_id}: {len(items)} produtos")
    print(f"Total de itens: {sum(len(items) for items in assortments.values())}")
    print("Exemplo:", selected[0])


if __name__ == "__main__":
    main()
