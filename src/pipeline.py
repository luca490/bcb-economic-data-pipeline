import logging
from pathlib import Path

import pandas as pd

from src.extract.raw_writer import extract_to_raw
from src.load.warehouse import load_fact
from src.quality.checks import run_checks
from src.transform.cleaner import count_raw_rows, transform_raw_file

logger = logging.getLogger(__name__)

# faixa plausivel por serie: (minimo, maximo)
FAIXAS = {
    11: (0.0, 1.0),  # Selic diaria em % ao dia
}

STAGING_DIR = Path("data/staging")


def step_extract(series_code, start_date, end_date):
    """Devolve o caminho do arquivo raw."""
    return str(extract_to_raw(series_code, start_date, end_date))


def step_transform(raw_path, series_code):
    """Le o raw, limpa e grava o resultado em parquet na staging. Devolve o caminho."""
    df = transform_raw_file(raw_path)
    STAGING_DIR.mkdir(parents=True, exist_ok=True)
    destino = STAGING_DIR / f"sgs_{series_code}_{Path(raw_path).stem}.parquet"
    df.to_parquet(destino, index=False)
    return str(destino)


def step_quality(staging_path, raw_path, series_code, max_dias_atraso=None):
    """Roda as regras. Levanta DataQualityError se o dado nao presta."""
    df = pd.read_parquet(staging_path)
    minimo, maximo = FAIXAS[series_code]
    run_checks(df, count_raw_rows(raw_path), minimo, maximo, max_dias_atraso)


def step_load(staging_path):
    """Carrega no warehouse. Devolve o numero de linhas."""
    return load_fact(pd.read_parquet(staging_path))


def run(series_code, start_date, end_date, max_dias_atraso=None):
    """Executa as 4 etapas em sequencia (uso local, sem Airflow)."""
    raw = step_extract(series_code, start_date, end_date)
    staging = step_transform(raw, series_code)
    step_quality(staging, raw, series_code, max_dias_atraso)
    return step_load(staging)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
    run(11, "01/01/2025", "31/03/2025")