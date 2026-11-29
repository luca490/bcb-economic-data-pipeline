from datetime import datetime, timedelta, timezone

from airflow.sdk import dag, task

SERIES_CODE = 11
JANELA_DIAS = 30
MAX_DIAS_ATRASO = 7


@dag(
    dag_id="bcb_selic_diaria",
    description="ETL diario da Selic (SGS 11): raw -> staging -> qualidade -> warehouse",
    schedule="0 8 * * 1-5",
    start_date=datetime(2025, 1, 1),
    catchup=False,
    default_args={"retries": 2, "retry_delay": timedelta(minutes=5)},
    tags=["bcb", "etl"],
)
def bcb_selic_diaria():
    @task
    def extract():
        from src.pipeline import step_extract

        hoje = datetime.now(timezone.utc).date()
        inicio = hoje - timedelta(days=JANELA_DIAS)
        return step_extract(
            SERIES_CODE, inicio.strftime("%d/%m/%Y"), hoje.strftime("%d/%m/%Y")
        )

    @task
    def transform(raw_path: str):
        from src.pipeline import step_transform

        return step_transform(raw_path, SERIES_CODE)

    @task(retries=0)
    def quality(staging_path: str, raw_path: str):
        from src.pipeline import step_quality

        step_quality(staging_path, raw_path, SERIES_CODE, MAX_DIAS_ATRASO)
        return staging_path

    @task
    def load(staging_path: str):
        from src.pipeline import step_load

        return step_load(staging_path)

    raw = extract()
    staging = transform(raw)
    aprovado = quality(staging, raw)
    load(aprovado)


bcb_selic_diaria()