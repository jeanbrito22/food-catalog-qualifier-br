"""Escolhe o limiar, a margem e a versão do texto do match por embedding, contra o gabarito.

Os produtos são divididos em duas metades (a mesma divisão do avaliar_match.py). A escolha usa só a metade
de calibração; a de teste mede o que foi escolhido, sem ter participado.
Critério: a maior cobertura com precisão a partir de --min-precision. Empate: a maior precisão.
Rode depois do `dbt build`, na raiz: python scripts/calibrar_embeddings.py
"""

import argparse
import os
from pathlib import Path

import duckdb

CATALOG_DIR = Path(__file__).resolve().parents[1] / "catalog"

VARIANTS = ["name", "name_brand"]
THRESHOLDS = [step / 100 for step in range(50, 99, 2)]
MARGINS = [0.0, 0.01, 0.02, 0.03, 0.05, 0.08, 0.1, 0.15, 0.2]

# "leftover" marca os itens que os degraus anteriores não resolveram: é só neles que o embedding atua no funil.
JUDGED = """
create temp table judged as
with truth as (
    select distinct store_id, store_item_id, truth_code
    from '../data/raw/store_items_truth.parquet'
),

already_matched as (
    select store_id, store_item_id from int_match__ean
    union all
    select store_id, store_item_id from int_match__similaridade
)

select
    c.text_variant,
    c.match_score,
    c.margin,
    p.ean = t.truth_code as is_right,
    hash(t.truth_code) % 2 = 1 as is_test,
    m.store_id is null as is_leftover
from int_match__candidatos_embedding as c
inner join truth as t using (store_id, store_item_id)
inner join dim_produto_canonico as p using (product_id)
left join already_matched as m using (store_id, store_item_id)
"""


def measure(con, variant, threshold, margin, is_test, only_leftover=False):
    """Devolve (itens avaliados, matches, certos) de uma combinação."""
    return con.execute(
        """
        select
            count(*),
            count(*) filter (where match_score >= $threshold and margin >= $margin),
            count(*) filter (where match_score >= $threshold and margin >= $margin and is_right)
        from judged
        where text_variant = $variant and is_test = $is_test and (is_leftover or not $only_leftover)
        """,
        {"variant": variant, "threshold": threshold, "margin": margin, "is_test": is_test,
         "only_leftover": only_leftover},
    ).fetchone()


def describe(total, matches, right):
    precision = f"{right / matches:.1%}" if matches else "-"
    return f"precisão {precision:>6}, cobertura {matches / total:>6.1%} ({right} certos em {matches} de {total})"


def choose(con, variant, min_precision):
    """A melhor combinação na calibração, ou None se nenhuma alcança a precisão mínima."""
    options = []
    for threshold in THRESHOLDS:
        for margin in MARGINS:
            _, matches, right = measure(con, variant, threshold, margin, is_test=False)
            if matches and right / matches >= min_precision:
                options.append((matches, right / matches, threshold, margin))
    return max(options) if options else None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=CATALOG_DIR / "catalog.duckdb", help="banco construído pelo dbt")
    parser.add_argument("--min-precision", type=float, default=0.95)
    args = parser.parse_args()
    db = args.db.resolve()

    # As views leem "../data/raw/...", caminho relativo à pasta catalog/.
    os.chdir(CATALOG_DIR)
    con = duckdb.connect(str(db), read_only=True)
    con.execute(JUDGED)

    for variant in VARIANTS:
        print(f"\n== {variant} ==")
        print("sem limiar nem margem, calibração:", describe(*measure(con, variant, 0.0, 0.0, is_test=False)))
        best = choose(con, variant, args.min_precision)
        if best is None:
            print(f"nenhuma combinação chega a {args.min_precision:.0%} na calibração")
            continue
        threshold, margin = best[2], best[3]
        print(f"escolhido: limiar {threshold:.2f}, margem {margin:.2f}")
        for label, only_leftover in (("todos os itens", False), ("só a sobra do funil", True)):
            for half, is_test in (("calibração", False), ("teste", True)):
                result = measure(con, variant, threshold, margin, is_test, only_leftover)
                print(f"  {label:<20} {half:<11} {describe(*result)}")


if __name__ == "__main__":
    main()
