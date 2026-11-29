import logging

from src.extract.raw_writer import extract_to_raw
from src.load.warehouse import load_fact
from src.transform.cleaner import transform_raw_file

logger = logging.getLogger(__name__)


def run(series_code, start_date, end_date):
    """Extract -> Raw -> Transform -> Load."""
    caminho = extract_to_raw(series_code, start_date, end_date)
    df = transform_raw_file(caminho)
    return load_fact(df)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(levelname)s | %(message)s")
    run(11, "01/01/2025", "31/03/2025")