import logging

from src.extract.raw_writer import extract_to_raw
from src.load.warehouse import load_fact
from src.quality.checks import run_checks
from src.transform.cleaner import count_raw_rows, transform_raw_file

logger = logging.getLogger(__name__)

# faixa plausivel por serie: (minimo, maximo)
FAIXAS = {
    11: (0.0, 1.0),  # Selic diaria em % ao dia
}


def run(series_code, start_date, end_date, max_dias_atraso=None):
    """Extract -> Raw -> Transform -> Quality -> Load."""
    caminho = extract_to_raw(series_code, start_date, end_date)
    brutas = count_raw_rows(caminho)
    df = transform_raw_file(caminho)

    minimo, maximo = FAIXAS[series_code]
    run_checks(df, brutas, minimo, maximo, max_dias_atraso)

    return load_fact(df)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
    run(11, "01/01/2025", "31/03/2025")