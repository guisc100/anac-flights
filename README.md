# anac-flights

A data pipeline that turns the monthly flight files published by ANAC (the Brazilian civil aviation authority) into a star schema and a public dashboard about air traffic and punctuality in Brazil.

![A monthly DAG takes the ANAC files all the way to the public dashboard](docs/architecture.png)

> **Status:** the local pipeline works end to end: ANAC files are downloaded and loaded by Airflow, dbt builds a star schema (one fact, six dimensions) with 80 passing tests, and the full history since January 2023 loads with one DAG run. Next: BigQuery and a public Looker Studio dashboard. See the [design](docs/design.md) and the [decisions](docs/adjustments-plan.md).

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
- **ANAC airline lists (national and foreign):** ICAO code and legal name of each airline.
- **OurAirports (public domain):** airports outside the Brazilian registry, kept as a small dbt seed.

The files have several quirks (a month naming trap in the URLs, unplanned legs without a schedule, extreme delays, airports missing from the registry). They are documented in [exploration notes](docs/exploration-notes.md), together with how each one is handled.

## Data model

`raw` (text as received) → `staging` (typed views, seeds) → `marts` (star schema):

| Table | Grain |
| --- | --- |
| `fct_flights` | one flight leg of a monthly VRA file; incremental by reference month, idempotent |
| `dim_airline`, `dim_airport`, `dim_line_type`, `dim_flight_status`, `dim_date`, `dim_delay_band` | one row per member |

Every dimension has reserved members `-1` (not informed), `-2` (not applicable) and `-3` (not found), so fact keys are never `NULL`. Surrogate keys are stable hashes of the natural key. Punctuality: a departure delay of 15 minutes or less is on time; extreme delays (over 24 hours) are flagged and kept out of averages.

## Run it with Airflow

You need Docker with Docker Compose v2.

```bash
git clone https://github.com/guisc100/anac-flights.git
cd anac-flights
cp .env.example .env            # set POSTGRES_PASSWORD (on Windows PowerShell: copy .env.example .env)
docker compose up -d --build    # PostgreSQL and Airflow (UI at http://localhost:8080)
```

In the Airflow UI:

- `anac_vra_history`: trigger once to load every month from 2023-01 to 2026-10 (change `start_month` and `end_month` for a different range). One month at a time, then one dbt run and one dbt test.
- `anac_vra_monthly`: runs on the 1st of each month for the latest published month, or trigger it with a `ref_month` such as `2024-11`.

Every step is idempotent: running a month again replaces its rows and never duplicates them.

## How to run one month by hand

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

# 5. Load the other reference data, then build everything with dbt and run its tests.
docker compose run --rm ingestion python download_airlines.py
docker compose run --rm ingestion python load_raw_airlines.py
docker compose run --rm dbt seed
docker compose run --rm dbt run
docker compose run --rm dbt test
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
| `dbt/` | dbt project: sources, staging views, seeds and the star schema in `marts` |
| `airflow/dags/` | Airflow DAGs (`anac_vra_monthly`: download, load and model one VRA month) |
| `docker/` | Dockerfiles and the SQL that creates the `raw`, `staging` and `marts` schemas |
| `docs/` | Design, plan, exploration notes and open decisions |

## Documentation

- [Design](docs/design.md): goals, data model, architecture and schedule.
- [January plan](docs/plan-january.md): the first month of implementation, task by task.
- [Exploration notes](docs/exploration-notes.md): what the data looks like and what that means for the model.
- [Adjustments plan](docs/adjustments-plan.md): modeling decisions, settled one at a time.
