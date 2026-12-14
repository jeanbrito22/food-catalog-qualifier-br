"""Mede o match contra o gabarito das lojas fictícias.

Duas perguntas:
1. Comparação: sozinhos e sobre os mesmos itens (ignorando o código de barras), texto ou embeddings?
2. Avaliação final: o que o pipeline entregou no fct_itens_loja está certo, por método e por confiança?

Junto com o calibrar_embeddings.py, é o único lugar que lê store_items_truth.parquet: nenhum modelo dbt tem
acesso ao gabarito, senão o match poderia "colar". Rode depois do `dbt build`, na raiz:
python scripts/avaliar_match.py
"""

import argparse
import os
from pathlib import Path

import duckdb
import yaml

CATALOG_DIR = Path(__file__).resolve().parents[1] / "catalog"

# A metade par dos produtos escolheu métrica, limiares e margem (ADRs 0008 e 0009); a ímpar não participou.
TRUTH = """
create temp table truth as
select distinct
    t.store_id,
    t.store_item_id,
    t.truth_code,
    hash(t.truth_code) % 2 = 1 as is_test
from '../data/raw/store_items_truth.parquet' as t
"""

# Cada método sozinho, sobre todos os itens, com a mesma regra de aceite que usa no funil.
COMPARISON = """
create temp table accepted as
select 'texto' as method, store_id, store_item_id, product_id
from int_match__candidatos_texto
where match_score >= getvariable('text_threshold') and tied_candidates = 1
union all
select 'embeddings' as method, store_id, store_item_id, product_id
from int_match__candidatos_embedding
where
    text_variant = getvariable('variant')
    and match_score >= getvariable('embedding_threshold')
    and margin >= getvariable('embedding_margin')
"""


def percent(part, whole):
    return f"{part / whole:.1%}" if whole else "-"


def header(first):
    print(f"{first:<28}{'matches':>8}{'certos':>8}{'precisão':>10}{'cobertura':>11}   metade de teste (precisão / cobertura)")


def line(label, matches, right, total, test_matches, test_right, test_total):
    print(f"{label:<28}{matches:>8}{right:>8}{percent(right, matches):>10}{percent(matches, total):>11}"
          f"   {percent(test_right, test_matches)} / {percent(test_matches, test_total)}")


def compare(con, total, test_total):
    print("\n1. Comparação sobre todos os itens, ignorando o código de barras\n")
    header("método")
    rows = con.execute("""
        select
            a.method,
            count(*),
            count(*) filter (where p.ean = t.truth_code),
            count(*) filter (where t.is_test),
            count(*) filter (where t.is_test and p.ean = t.truth_code)
        from accepted as a
        inner join truth as t using (store_id, store_item_id)
        inner join dim_produto_canonico as p using (product_id)
        group by a.method
        order by a.method desc
    """).fetchall()
    for method, matches, right, test_matches, test_right in rows:
        line(method, matches, right, total, test_matches, test_right, test_total)

    both, only_text, only_embedding, neither = con.execute("""
        with hits as (
            select
                t.store_id,
                t.store_item_id,
                coalesce(bool_or(a.method = 'texto' and p.ean = t.truth_code), false) as by_text,
                coalesce(bool_or(a.method = 'embeddings' and p.ean = t.truth_code), false) as by_embedding
            from truth as t
            left join accepted as a using (store_id, store_item_id)
            left join dim_produto_canonico as p using (product_id)
            group by t.store_id, t.store_item_id
        )

        select
            count(*) filter (where by_text and by_embedding),
            count(*) filter (where by_text and not by_embedding),
            count(*) filter (where not by_text and by_embedding),
            count(*) filter (where not by_text and not by_embedding)
        from hits
    """).fetchone()
    print(f"\nItens acertados pelos dois: {both}; só pelo texto: {only_text}; "
          f"só pelos embeddings: {only_embedding}; por nenhum: {neither}")


def evaluate(con, total, test_total):
    print("\n2. Avaliação final (fct_itens_loja)\n")
    header("recorte")
    # Cada linha do fato entra no seu método, na sua confiança e no total.
    rows = con.execute("""
        with judged as (
            select f.match_method, f.match_confidence, p.ean = t.truth_code as is_right, t.is_test
            from fct_itens_loja as f
            inner join truth as t using (store_id, store_item_id)
            inner join dim_produto_canonico as p using (product_id)
        ),

        slices as (
            select 1 as position, 'método: ' || match_method as label, is_right, is_test from judged
            union all
            select 2, 'confiança: ' || match_confidence, is_right, is_test from judged
            union all
            select 3, 'funil completo', is_right, is_test from judged
        )

        select
            label,
            count(*),
            count(*) filter (where is_right),
            count(*) filter (where is_test),
            count(*) filter (where is_test and is_right)
        from slices
        group by position, label
        order by position, label
    """).fetchall()
    for label, matches, right, test_matches, test_right in rows:
        line(label, matches, right, total, test_matches, test_right, test_total)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--db", type=Path, default=CATALOG_DIR / "catalog.duckdb", help="banco construído pelo dbt")
    args = parser.parse_args()
    db = args.db.resolve()

    # As views leem "../data/raw/...", caminho relativo à pasta catalog/.
    os.chdir(CATALOG_DIR)
    # Os limiares vêm do projeto dbt, para a avaliação não divergir do pipeline.
    dbt_vars = yaml.safe_load(Path("dbt_project.yml").read_text(encoding="utf-8"))["vars"]

    con = duckdb.connect(str(db), read_only=True)
    con.execute("set variable text_threshold = ?", [dbt_vars["text_match_threshold"]])
    con.execute("set variable variant = ?", [dbt_vars["embedding_text_variant"]])
    con.execute("set variable embedding_threshold = ?", [dbt_vars["embedding_match_threshold"]])
    con.execute("set variable embedding_margin = ?", [dbt_vars["embedding_match_margin"]])
    con.execute(TRUTH)
    con.execute(COMPARISON)

    total, test_total = con.execute(
        "select count(*), count(*) filter (where is_test) from truth "
        "semi join int_lojas__itens using (store_id, store_item_id)").fetchone()
    print(f"Itens: {total} ({test_total} na metade de teste)")
    compare(con, total, test_total)
    evaluate(con, total, test_total)


if __name__ == "__main__":
    main()
