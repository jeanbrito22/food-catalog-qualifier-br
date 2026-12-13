"""Mede o funil de match (código de barras e texto) contra o gabarito das lojas fictícias.

É o único lugar que lê store_items_truth.parquet: nenhum modelo dbt tem acesso ao gabarito, senão o
match poderia "colar". Rode depois do `dbt build`, na raiz: python scripts/avaliar_match.py
"""

import argparse
import os
from pathlib import Path

import duckdb

CATALOG_DIR = Path(__file__).resolve().parents[1] / "catalog"

# Um registro por item e por linha do relatório. "text_without_tie_rule" não faz parte do funil: serve
# para ver o que a regra de empate evita, aceitando o desempate arbitrário (menor product_id).
MATCHES = """
create temp table matches as
select 1 as position, 'ean' as step, store_id, store_item_id, product_id from int_match__ean
union all
select 2, 'texto', store_id, store_item_id, product_id from int_match__similaridade
union all
select 3, 'funil (ean + texto)', store_id, store_item_id, product_id from int_match__ean
union all
select 3, 'funil (ean + texto)', store_id, store_item_id, product_id from int_match__similaridade
union all
select 4, 'texto sem a regra de empate', c.store_id, c.store_item_id, c.product_id
from int_match__candidatos_texto as c
anti join int_match__ean as e using (store_id, store_item_id)
where c.match_score >= getvariable('threshold')
union all
select 5, 'só os empatados (desempate)', c.store_id, c.store_item_id, c.product_id
from int_match__candidatos_texto as c
anti join int_match__ean as e using (store_id, store_item_id)
where c.match_score >= getvariable('threshold') and c.tied_candidates > 1
"""

# A metade par dos produtos escolheu a métrica e o limiar (ADR 0008); a ímpar não participou.
REPORT = """
with truth as (
    select distinct store_id, store_item_id, truth_code
    from '../data/raw/store_items_truth.parquet'
),

judged as (
    select m.position, m.step, p.ean = t.truth_code as is_right, hash(t.truth_code) % 2 = 1 as held_out
    from matches as m
    inner join truth as t using (store_id, store_item_id)
    inner join dim_produto_canonico as p using (product_id)
)

select
    step,
    count(*) as matches,
    count(*) filter (where is_right) as right_ones,
    avg(is_right::int) as precision_all,
    count(*) filter (where held_out) as matches_held_out,
    avg(is_right::int) filter (where held_out) as precision_held_out
from judged
group by position, step
order by position
"""


def percent(value):
    return "-" if value is None else f"{value:.1%}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=CATALOG_DIR / "catalog.duckdb", help="banco construído pelo dbt")
    parser.add_argument("--threshold", type=float, default=0.4, help="o mesmo de text_match_threshold no dbt")
    args = parser.parse_args()
    db = args.db.resolve()

    # As views leem "../data/raw/...", caminho relativo à pasta catalog/.
    os.chdir(CATALOG_DIR)
    con = duckdb.connect(str(db), read_only=True)
    con.execute(f"set variable threshold = {args.threshold}")
    con.execute(MATCHES)

    total = con.execute("select count(*) from int_lojas__itens").fetchone()[0]
    print(f"Itens: {total}\n")
    print(f"{'degrau':<30}{'matches':>8}{'certos':>8}{'precisão':>10}{'cobertura':>11}   metade não usada na calibração")
    for step, matches, right, precision, held, precision_held in con.execute(REPORT).fetchall():
        print(f"{step:<30}{matches:>8}{right:>8}{percent(precision):>10}{percent(matches / total):>11}"
              f"   {percent(precision_held)} de {held}")


if __name__ == "__main__":
    main()
