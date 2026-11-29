CREATE SCHEMA IF NOT EXISTS marts;

-- Dimensao: descreve cada serie
CREATE TABLE IF NOT EXISTS marts.dim_serie (
    series_code   INTEGER PRIMARY KEY,
    nome          TEXT NOT NULL,
    unidade       TEXT NOT NULL,
    periodicidade TEXT NOT NULL
);

-- Fato: um valor por serie por dia
CREATE TABLE IF NOT EXISTS marts.fact_serie_diaria (
    series_code INTEGER       NOT NULL REFERENCES marts.dim_serie (series_code),
    data        DATE          NOT NULL,
    valor       NUMERIC(18,8) NOT NULL,
    ingested_at TIMESTAMPTZ   NOT NULL,
    PRIMARY KEY (series_code, data)
);

CREATE INDEX IF NOT EXISTS idx_fact_serie_data ON marts.fact_serie_diaria (data);

INSERT INTO marts.dim_serie (series_code, nome, unidade, periodicidade) VALUES
    (11, 'Taxa Selic diaria', '% ao dia', 'diaria')
ON CONFLICT (series_code) DO NOTHING;