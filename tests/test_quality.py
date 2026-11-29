import pandas as pd
import pytest

from src.quality.checks import (
    DataQualityError,
    check_freshness,
    check_no_duplicates,
    check_no_nulls,
    check_not_empty,
    check_row_loss,
    check_value_range,
)


def df_ok():
    return pd.DataFrame({
        "series_code": [11, 11],
        "data": pd.to_datetime(["2025-01-02", "2025-01-03"]),
        "valor": [0.04, 0.05],
    })


def test_df_vazio_falha():
    with pytest.raises(DataQualityError):
        check_not_empty(df_ok().iloc[0:0])


def test_nulos_falham():
    df = df_ok()
    df.loc[0, "valor"] = None
    with pytest.raises(DataQualityError):
        check_no_nulls(df)


def test_duplicatas_falham():
    df = pd.concat([df_ok(), df_ok().iloc[[0]]])
    with pytest.raises(DataQualityError):
        check_no_duplicates(df)


def test_valor_fora_da_faixa_falha():
    df = df_ok()
    df.loc[0, "valor"] = 999
    with pytest.raises(DataQualityError):
        check_value_range(df, 0.0, 1.0)


def test_valor_dentro_da_faixa_passa():
    check_value_range(df_ok(), 0.0, 1.0)


def test_dado_antigo_falha_no_frescor():
    with pytest.raises(DataQualityError):
        check_freshness(df_ok(), max_dias=5, hoje="2025-02-01")


def test_dado_recente_passa_no_frescor():
    check_freshness(df_ok(), max_dias=5, hoje="2025-01-05")


def test_perda_grande_de_linhas_falha():
    with pytest.raises(DataQualityError):
        check_row_loss(linhas_brutas=100, linhas_limpas=50)


def test_perda_pequena_passa():
    check_row_loss(linhas_brutas=100, linhas_limpas=95)