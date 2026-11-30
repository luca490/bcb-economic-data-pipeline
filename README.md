# Pipeline ETL da Selic (Banco Central do Brasil)

![CI]([![CI](https://github.com/luca490/bcb-economic-data-pipeline/actions/workflows/ci.yml/badge.svg)](https://github.com/luca490/bcb-economic-data-pipeline/actions/workflows/ci.yml))

Pipeline de dados ponta a ponta que extrai a taxa Selic diária da API pública do
Banco Central (SGS), guarda o dado bruto, limpa, valida a qualidade e carrega em um
data warehouse PostgreSQL. Orquestrado com Apache Airflow e executado em Docker.

## Arquitetura

![DAG no Airflow](docs/img/dag-graph.png)

```mermaid
flowchart LR
    A[API BCB / SGS] --> B[extract]
    B --> C[(raw: JSON)]
    C --> D[transform]
    D --> E[(staging: Parquet)]
    E --> F{quality}
    F -- aprovado --> G[load]
    F -- reprovado --> H[falha da DAG]
    G --> I[(PostgreSQL: marts)]
```

| Camada | Formato | Papel |
|---|---|---|
| raw | JSON com metadados | Dado exatamente como a API devolveu, com data de ingestão |
| staging | Parquet | Dado limpo, com tipos corretos |
| marts | PostgreSQL | Tabela fato `fact_serie_diaria` e dimensão `dim_serie` |

## Tecnologias

Python, Pandas, PostgreSQL, Apache Airflow 3, Docker Compose, pytest e GitHub Actions.

## Como rodar

Pré-requisitos: Docker Desktop e Python 3.13 ou superior.

```bash
git clone https://github.com/luca490/bcb-economic-data-pipeline.git
cd bcb-economic-data-pipeline
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\Activate.ps1
pip install -r requirements.txt
cp .env.example .env             # edite as senhas
```

**Só o warehouse + execução local:**

```bash
docker compose up -d postgres
python -m src.pipeline
```

**Com o Airflow** (precisa de cerca de 4 GB de RAM disponíveis para o Docker):

```bash
docker compose up -d
```

Abra http://localhost:8080 e ative a DAG `bcb_selic_diaria`.
O login está desativado de propósito (uso local apenas).

**Testes:**

```bash
python -m pytest -v
```

## Orquestração

A DAG `bcb_selic_diaria` roda de segunda a sexta, às 8h UTC, com 4 tarefas encadeadas:
`extract → transform → quality → load`.

## Decisões técnicas

| Decisão | Por quê |
|---|---|
| Guardar o dado bruto sem alterar | Um bug na limpeza se corrige reprocessando o raw, sem depender da API |
| Retry só em erros temporários (timeout, conexão, 5xx) | Um 404 vai se repetir igual, então tentar de novo só atrasa a falha |
| | Backoff exponencial (1s, depois 2s entre as 3 tentativas) | Dá tempo à API de se recuperar | |
| Data lida com `format="%d/%m/%Y"` | A API devolve `dd/mm/aaaa`, e a leitura ambígua troca dia e mês sem avisar |
| `valor` aceita vírgula ou ponto | O formato do dado externo não é confiável |
| `NUMERIC` no banco | Decimal exato, sem erro de ponto flutuante |
| Escrita atômica do raw (arquivo temporário e `replace`) | Uma queda no meio não deixa um JSON pela metade |
| UTC em todos os horários | Evita ambiguidade de fuso e horário de verão |
| Regras de qualidade barram a carga | Melhor falhar com erro claro do que carregar dado ruim em silêncio |
| `retries=0` na tarefa de qualidade | Dado ruim não muda em 5 minutos |
| Banco de metadados do Airflow separado do warehouse | Tabelas de controle não se misturam com dado de negócio |

### Perguntas que o projeto responde

**Por que a chave primária é `(series_code, data)` e não só `data`?**
A data sozinha se repete quando existe mais de uma série, porque cada série tem um valor por dia. A chave `(series_code, data)` identifica cada linha de forma única e deixa o modelo pronto para incluir outras séries, como dólar e IPCA.

**Por que a senha fica no `.env` e não no `docker-compose.yml`?**
O `docker-compose.yml` vai para o GitHub, então qualquer senha escrita nele ficaria pública. O `.env` guarda o segredo apenas na máquina local e fica fora do Git, enquanto o `.env.example` mostra quais variáveis existem, sem os valores.

**O que aconteceria sem o `ON CONFLICT` ao rodar o pipeline duas vezes?**
A primeira execução grava normalmente. Na segunda, o banco recusa as linhas repetidas e reverte a carga inteira, o que no Airflow faria toda reexecução falhar para sempre. Se nem a chave primária existisse, o cenário seria pior: o banco aceitaria tudo e a tabela ficaria com o dobro das linhas, sem nenhum erro avisando.

## Qualidade de dados

Regras aplicadas antes da carga (`src/quality/checks.py`): DataFrame não vazio, sem
nulos, sem duplicatas em `(series_code, data)`, valor dentro da faixa esperada,
perda de linhas na limpeza abaixo de 10% e frescor do dado (máximo de 7 dias de atraso).

## Estrutura do projeto

```
├── dags/                 DAG do Airflow
├── docker/               Dockerfile e dependências do Airflow
├── sql/                  DDL do schema marts
├── src/
│   ├── extract/          cliente da API (retry) e gravação do raw
│   ├── transform/        limpeza com Pandas
│   ├── quality/          regras de qualidade
│   ├── load/             carga idempotente (upsert)
│   └── pipeline.py       etapas reutilizáveis
├── tests/                19 testes (pytest)
└── .github/workflows/    CI
```

## Limitações conhecidas e próximos passos

- Hoje só a Selic diária (série 11) está configurada. Dólar e IPCA exigem uma faixa de
  valores plausíveis para cada série em `FAIXAS`.
- A janela de extração é fixa (últimos 30 dias), segura porque a carga é idempotente.
- O login do Airflow está desativado, o que só serve para uso local.
- Evoluções possíveis: PySpark para volumes maiores, dbt para os marts, dashboard.