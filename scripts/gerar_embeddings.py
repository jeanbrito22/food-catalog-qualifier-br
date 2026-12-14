"""Gera um vetor por texto distinto de produto (itens das lojas e catálogo) e grava em Parquet.

Lê os nomes já normalizados do banco, então precisa da silver e da dimensão construídas. Grava duas versões
de cada nome (só o nome e nome com marca), para a avaliação escolher a melhor.
Uso, na raiz: python scripts/gerar_embeddings.py
"""

import argparse
import os
from pathlib import Path

import duckdb
import pyarrow as pa
import pyarrow.parquet as pq
import yaml
from sentence_transformers import SentenceTransformer

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / "scripts" / "config" / "embeddings.yml"
OUTPUT = ROOT / "data" / "raw" / "name_embeddings.parquet"

# O texto é a chave: nomes repetidos entre lojas viram um vetor só, e o dbt junta pelo próprio texto.
# concat_ws ignora marca nula, então item sem marca tem as duas versões iguais.
TEXTS = """
with names as (
    select item_name as name, brand from int_lojas__itens
    union all
    select product_name_normalized, brand from dim_produto_canonico
)

select name as input_text from names where nullif(name, '') is not null
union
select concat_ws(' ', name, brand) from names where nullif(name, '') is not null
order by input_text
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=ROOT / "catalog" / "catalog.duckdb", help="banco construído pelo dbt")
    args = parser.parse_args()
    config = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))

    db = args.db.resolve()

    # As views leem "../data/raw/...", caminho relativo à pasta catalog/.
    os.chdir(ROOT / "catalog")
    # Fecha a conexão antes de codificar, para não segurar o arquivo do banco à toa.
    with duckdb.connect(str(db), read_only=True) as con:
        texts = [row[0] for row in con.execute(TEXTS).fetchall()]

    model = SentenceTransformer(config["model"], revision=config["revision"], device="cpu")
    # Vetores de tamanho 1: o cosseno vira um produto escalar, e a distância do vss fica comparável.
    vectors = model.encode(texts, batch_size=64, normalize_embeddings=True, show_progress_bar=False)

    table = pa.table({
        "input_text": pa.array(texts, pa.string()),
        "embedding": pa.FixedSizeListArray.from_arrays(pa.array(vectors.reshape(-1), pa.float32()), vectors.shape[1]),
    })
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    pq.write_table(table, OUTPUT)
    print(f"{len(texts)} textos, vetores de {vectors.shape[1]} dimensões em {OUTPUT.relative_to(ROOT).as_posix()}")


if __name__ == "__main__":
    main()
