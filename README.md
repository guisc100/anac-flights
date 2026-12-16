# anac-flights

A data pipeline that turns the monthly flight files published by ANAC (the Brazilian civil aviation authority) into a star schema and a public dashboard about air traffic and punctuality in Brazil.

![A monthly DAG takes the ANAC files all the way to the public dashboard](docs/architecture.png)

> **Status:** the local phase is under construction. Download, raw load and dbt staging work for one month of data; the star schema, the monthly Airflow DAG and the full history (from January 2023) come next, then BigQuery and a public Looker Studio dashboard. See [the plan](docs/plan-january.md) and the [design](docs/design.md).

## What it will answer

- How many flights are there per day?
- Which airports and routes have the most departures and arrivals?
- Which airlines fly the most, and how punctual is each one?

## Stack

| Layer | Tool |
| --- | --- |
| Orchestration | Apache Airflow 3 (Docker) |
| Ingestion | Python (`requests`, `psycopg`) |
| Development database | PostgreSQL 16 |
| Transformation and tests | dbt Core 1.11 |
| Production database (planned) | Google BigQuery, free tier |
| Dashboard (planned) | Looker Studio |

## Data

Public open data from ANAC, no private data:

- **VRA (Voo Regular Ativo):** one CSV per month with every flight leg, its scheduled and actual times and its status.
- **Public aerodrome registry:** code, name, state and coordinates of Brazilian public aerodromes.

The files have several quirks (a month naming trap in the URLs, unplanned legs without a schedule, extreme delays, airports missing from the registry). They are documented in [exploration notes](docs/exploration-notes.md), together with how each one is handled.

## How to run one month

You need Docker with Docker Compose v2.

```bash
git clone https://github.com/guisc100/anac-flights.git
cd anac-flights

# 1. Configure. Edit .env and set POSTGRES_PASSWORD (the other values have defaults).
cp .env.example .env            # on Windows PowerShell: copy .env.example .env

# 2. Start PostgreSQL and Airflow (the Airflow UI is at http://localhost:8080).
docker compose up -d

# 3. Download one month of VRA and the aerodrome registry into data/raw/.
docker compose run --rm ingestion python download_vra.py --month 2024-11
docker compose run --rm ingestion python download_aerodromes.py

# 4. Load them into the raw schema. Running a load twice leaves the same rows.
docker compose run --rm ingestion python load_raw_vra.py --month 2024-11
docker compose run --rm ingestion python load_raw_aerodromes.py

# 5. Build the dbt staging views and run their tests.
docker compose run --rm dbt run --select staging
docker compose run --rm dbt test --select staging
```

The unit tests of the ingestion code run with:

```bash
docker compose run --rm ingestion python -m unittest discover -s tests -t .
```

To start from zero, remove the containers and the database volume with `docker compose down -v`.

## Repository layout

| Path | Content |
| --- | --- |
| `docker-compose.yml` | PostgreSQL, Airflow, and the on-demand `ingestion` and `dbt` services |
| `ingestion/` | Download and raw load scripts (Python), with unit tests |
| `dbt/` | dbt project: sources and staging models today, marts next |
| `airflow/dags/` | Airflow DAGs (`anac_vra_monthly`: download, load and model one VRA month) |
| `docker/` | Dockerfiles and the SQL that creates the `raw`, `staging` and `marts` schemas |
| `docs/` | Design, plan, exploration notes and open decisions |

## Documentation

- [Design](docs/design.md): goals, data model, architecture and schedule.
- [January plan](docs/plan-january.md): the first month of implementation, task by task.
- [Exploration notes](docs/exploration-notes.md): what the data looks like and what that means for the model.
- [Adjustments plan](docs/adjustments-plan.md): modeling decisions, settled one at a time.
