import logging

import pandas as pd

logger = logging.getLogger(__name__)


class DataQualityError(Exception):
    """O dado nao passou nas regras de qualidade e nao deve ser carregado."""


def check_not_empty(df):
    if df.empty:
        raise DataQualityError("DataFrame vazio: nenhuma linha para carregar")


def check_no_nulls(df, colunas=("series_code", "data", "valor")):
    for coluna in colunas:
        nulos = int(df[coluna].isna().sum())
        if nulos:
            raise DataQualityError(f"Coluna '{coluna}' tem {nulos} valores nulos")


def check_no_duplicates(df):
    duplicadas = int(df.duplicated(subset=["series_code", "data"]).sum())
    if duplicadas:
        raise DataQualityError(f"{duplicadas} linhas duplicadas em (series_code, data)")


def check_value_range(df, minimo, maximo):
    fora = df[(df["valor"] < minimo) | (df["valor"] > maximo)]
    if not fora.empty:
        exemplo = fora.iloc[0]
        raise DataQualityError(
            f"{len(fora)} valores fora da faixa [{minimo}, {maximo}]. "
            f"Exemplo: {exemplo['data'].date()} = {exemplo['valor']}"
        )


def check_freshness(df, max_dias, hoje=None):
    hoje = pd.Timestamp(hoje) if hoje is not None else pd.Timestamp.now().normalize()
    ultima = df["data"].max()
    atraso = (hoje - ultima).days
    if atraso > max_dias:
        raise DataQualityError(
            f"Dado desatualizado: ultima data {ultima.date()} ({atraso} dias de atraso, limite {max_dias})"
        )


def check_row_loss(linhas_brutas, linhas_limpas, max_perda=0.10):
    if linhas_brutas == 0:
        return
    perda = 1 - linhas_limpas / linhas_brutas
    if perda > max_perda:
        raise DataQualityError(
            f"{perda:.0%} das linhas foram descartadas na limpeza (limite {max_perda:.0%})"
        )


def run_checks(df, linhas_brutas, minimo, maximo, max_dias_atraso=None):
    """Roda todas as regras. A primeira que falhar interrompe o pipeline."""
    check_not_empty(df)
    check_no_nulls(df)
    check_no_duplicates(df)
    check_value_range(df, minimo, maximo)
    check_row_loss(linhas_brutas, len(df))
    if max_dias_atraso is not None:
        check_freshness(df, max_dias_atraso)
    logger.info("Qualidade OK: %s linhas aprovadas", len(df))