"""Baixa uma amostra de produtos brasileiros do Open Food Facts (o gabarito do catálogo).

Uso (na raiz do repositório, com o .venv ativado):
    python scripts/baixar_off_brasil.py --describe   # só mostra as colunas do dataset
    python scripts/baixar_off_brasil.py              # baixa a amostra para data/raw/
    python scripts/baixar_off_brasil.py --limite 500 # amostra menor

Por que Parquet e não a API: a API limita a 100 requisições por minuto e não tem busca em texto livre.
O Parquet é lido pelo DuckDB direto do Hugging Face, e o filtro roda na consulta, então só o que
interessa é baixado.
"""

import argparse
import os
from pathlib import Path

import duckdb
from dotenv import load_dotenv

load_dotenv()  # lê o .env (fora do git) para o os.getenv enxergar o HF_TOKEN

FONTE = "hf://datasets/openfoodfacts/product-database/food.parquet"
DESTINO = Path("data/raw/off_brasil.parquet")

# Colunas mínimas para o gabarito. product_name vem como lista de {lang, text}: a escolha do
# idioma fica para a camada silver, porque a ingestão deve guardar o dado como chegou.
COLUNAS = "code, product_name, brands, quantity, categories_tags, countries_tags, lang, last_modified_t"


def conectar() -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    con.sql("INSTALL httpfs; LOAD httpfs;")  # permite ler o caminho hf://

    # Com token, o Hugging Face libera um limite de requisições bem maior (sem ele, deu HTTP 429).
    token = os.getenv("HF_TOKEN")
    if not token:
        print("Aviso: HF_TOKEN não definido no .env; seguindo sem autenticação (pode dar HTTP 429).")
        return con
    try:
        # O DuckDB só aceita o valor dentro do SQL, então escapamos aspas simples.
        token_sql = token.replace("'", "''")
        con.sql(f"CREATE SECRET hf_token (TYPE HUGGINGFACE, TOKEN '{token_sql}')")
    except Exception:
        # Mensagem genérica de propósito: o erro do DuckDB poderia repetir o SQL, e o SQL contém o token.
        raise SystemExit("Não consegui criar o secret do Hugging Face. Confira o HF_TOKEN no .env.") from None
    print("Autenticado no Hugging Face com HF_TOKEN.")
    return con


def descrever(con: duckdb.DuckDBPyConnection) -> None:
    # As colunas do dataset mudam com o tempo, então sempre se inspeciona antes de consultar.
    print(con.sql(f"DESCRIBE SELECT * FROM '{FONTE}'").df()[["column_name", "column_type"]].to_string())


def baixar(con: duckdb.DuckDBPyConnection, limite: int) -> None:
    DESTINO.parent.mkdir(parents=True, exist_ok=True)
    # Filtramos o Brasil na consulta e exigimos um código de barras, que é a chave do gabarito.
    con.sql(
        f"""
        COPY (
            SELECT {COLUNAS}
            FROM '{FONTE}'
            WHERE list_contains(countries_tags, 'en:brazil')
              AND code IS NOT NULL AND code <> ''
            LIMIT {limite}
        ) TO '{DESTINO.as_posix()}' (FORMAT parquet)
        """
    )
    total, distintos = con.sql(
        f"SELECT count(*), count(DISTINCT code) FROM '{DESTINO.as_posix()}'"
    ).fetchone()
    print(f"{total} produtos ({distintos} códigos distintos) salvos em {DESTINO}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--describe", action="store_true", help="só mostra as colunas do dataset")
    parser.add_argument("--limite", type=int, default=2000, help="máximo de produtos (padrão: 2000)")
    args = parser.parse_args()

    conexao = conectar()
    descrever(conexao) if args.describe else baixar(conexao, args.limite)
