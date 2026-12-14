"""Experimento: busca de vizinhos com o índice HNSW da extensão vss, comparada com a busca exata.

Não faz parte do pipeline (ADR 0010). Monta tudo em memória e não usa o gabarito: a referência é o
resultado exato. Rode depois do `dbt build` e do gerar_embeddings.py, na raiz:
python scripts/experimento_vss.py
"""

import argparse
import os
import time
from pathlib import Path

import duckdb
import yaml

CATALOG_DIR = Path(__file__).resolve().parents[1] / "catalog"

# Mesmo texto do degrau de embeddings (nome com marca, conforme as vars do dbt).
LOAD = """
create table products as
select
    p.product_id,
    p.quantity_value,
    p.quantity_unit,
    e.embedding::float[384] as embedding
from "{db}".dim_produto_canonico as p
inner join '../data/raw/name_embeddings.parquet' as e
    on e.input_text = concat_ws(' ', p.product_name_normalized, p.brand)
where p.product_name_normalized is not null;

create table items as
select
    i.store_id,
    i.store_item_id,
    i.quantity_value,
    i.quantity_unit,
    e.embedding::float[384] as embedding
from "{db}".int_lojas__itens as i
inner join '../data/raw/name_embeddings.parquet' as e
    on e.input_text = concat_ws(' ', i.item_name, i.brand);
"""

# O índice só é usado nesta forma: ordenar pela distância a um vetor constante e limitar em k.
NEAREST = """
select
    product_id,
    quantity_value,
    quantity_unit,
    array_cosine_distance(embedding, $query::float[384]) as distance
from products
order by array_cosine_distance(embedding, $query::float[384])
limit {k}
"""


def compatible(item_quantity, item_unit, quantity, unit):
    """A mesma regra da macro compatible_quantity."""
    return item_quantity is None or quantity is None or (item_quantity == quantity and item_unit == unit)


def search(con, items, k):
    """Um item por consulta. Devolve os vizinhos de cada um e o tempo total."""
    start = time.perf_counter()
    found = [con.execute(NEAREST.format(k=k), {"query": item[2]}).fetchall() for item in items]
    return found, time.perf_counter() - start


def recall(found, items, best, filtered):
    """Fração dos itens em que o primeiro vizinho (depois do filtro, se houver) é tão bom quanto o exato."""
    hits = empty = 0
    for neighbours, item, distance in zip(found, items, best):
        if filtered:
            neighbours = [n for n in neighbours if compatible(item[0], item[1], n[1], n[2])]
        if not neighbours:
            empty += 1
        elif neighbours[0][3] <= distance + 1e-6:
            hits += 1
    return hits / len(items), empty


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--db", type=Path, default=CATALOG_DIR / "catalog.duckdb", help="banco construído pelo dbt")
    args = parser.parse_args()
    db = args.db.resolve()
    os.chdir(CATALOG_DIR)
    threshold = yaml.safe_load(Path("dbt_project.yml").read_text(encoding="utf-8"))["vars"]["embedding_match_threshold"]

    con = duckdb.connect()  # em memória: o índice não é gravado no catalog.duckdb
    con.execute("install vss")
    con.execute("load vss")
    # O apelido tem que ser o nome do arquivo: as views do dbt guardam esse nome nas referências.
    con.execute(f"attach '{db.as_posix()}' as \"{db.stem}\" (read_only)")
    con.execute(LOAD.format(db=db.stem))

    items = []
    exact_all, exact_filtered = [], []
    rows = con.execute("""
        select
            i.quantity_value,
            i.quantity_unit,
            i.embedding,
            min(array_cosine_distance(i.embedding, p.embedding)) as best_any,
            min(array_cosine_distance(i.embedding, p.embedding)) filter (where
                i.quantity_value is null or p.quantity_value is null
                or (i.quantity_value = p.quantity_value and i.quantity_unit = p.quantity_unit)
            ) as best_compatible
        from items as i
        cross join products as p
        group by i.store_id, i.store_item_id, i.quantity_value, i.quantity_unit, i.embedding
    """).fetchall()
    for quantity, unit, vector, best_any, best_compatible in rows:
        if best_compatible is not None:
            items.append((quantity, unit, vector))
            exact_all.append(best_any)
            exact_filtered.append(best_compatible)

    products = con.execute("select count(*) from products").fetchone()[0]
    print(f"{len(items)} itens contra {products} produtos\n")

    _, exact_time = search(con, items, k=1)
    print(f"sem índice, um item por consulta: {exact_time:.1f} s")

    start = time.perf_counter()
    con.execute("create index products_hnsw on products using hnsw (embedding) with (metric = 'cosine')")
    print(f"criação do índice HNSW: {time.perf_counter() - start:.1f} s")
    plan = con.execute("explain " + NEAREST.format(k=1), {"query": items[0][2]}).fetchall()
    print("índice usado na consulta:", "sim" if "HNSW_INDEX_SCAN" in plan[0][1] else "NÃO")

    print(f"\n{'k':>4}{'tempo':>9}{'vizinho exato':>16}{'com filtro de quantidade':>27}{'ficam sem vizinho':>20}")
    for k in (1, 5, 20, 100):
        found, elapsed = search(con, items, k)
        any_recall, _ = recall(found, items, exact_all, filtered=False)
        filtered_recall, empty = recall(found, items, exact_filtered, filtered=True)
        print(f"{k:>4}{elapsed:>7.1f} s{any_recall:>16.1%}{filtered_recall:>27.1%}{empty:>20}")

    exact_accepted = sum(distance <= 1 - threshold for distance in exact_filtered)
    print(f"\nCom o limiar {threshold} e o filtro, a busca exata aceita {exact_accepted} itens (antes da margem).")


if __name__ == "__main__":
    main()
