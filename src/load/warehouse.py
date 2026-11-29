import logging
import os
from decimal import Decimal

import psycopg
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

load_dotenv(override=True)

UPSERT_SQL = """
INSERT INTO marts.fact_serie_diaria (series_code, data, valor, ingested_at)
VALUES (%s, %s, %s, %s)
ON CONFLICT (series_code, data)
DO UPDATE SET valor = EXCLUDED.valor, ingested_at = EXCLUDED.ingested_at
"""


def get_connection():
    """Abre conexao usando as variaveis do .env."""
    return psycopg.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        dbname=os.environ["POSTGRES_DB"],
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
    )


def load_fact(df):
    """Grava o DataFrame limpo na tabela fato. Seguro para rodar varias vezes."""
    linhas = [
        (
            int(r.series_code),
            r.data.date(),
            Decimal(str(r.valor)),
            r.ingested_at.to_pydatetime(),
        )
        for r in df.itertuples(index=False)
    ]

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.executemany(UPSERT_SQL, linhas)

    logger.info("Carga concluida: %s linhas processadas", len(linhas))
    return len(linhas)