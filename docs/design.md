# ANAC: Brazilian flights data pipeline

Dec 15, 2026

A public GitHub project that turns the monthly flight files published by ANAC (the Brazilian civil aviation authority) into a star schema and a public dashboard about air traffic and punctuality in Brazil, ready by March 2027.

## Intent

The project exists to demonstrate the stack that international Analytics Engineer and Data Engineer roles ask for: dbt, Airflow, Docker, cloud and Git, plus dimensional modeling and documentation in English. It builds on prior experience with Oracle, ODI, PL/SQL and Power BI.

The audience is a technical recruiter or a data manager. They should understand the project in 30 seconds from the README, see the dashboard working through a link, and be able to run everything with one command.

## Goals, non-goals, and what would count as a failure

**Goals**

- End-to-end pipeline: download ANAC files → raw load → dbt transformation → star schema → dashboard.
- Reproducible: `docker compose up` starts Airflow, Postgres and dbt on any machine with Docker.
- Incremental, idempotent monthly load: running the same month twice neither duplicates nor changes anything.
- Data quality tests in dbt on every load.
- Public dashboard with a link, running on BigQuery.
- README in English with an architecture diagram, decisions and how to run.

**Non-goals (out of this version)**

- Real-time or streaming.
- Machine learning or delay prediction.
- BTS data (US). It stays as an optional extension after March.
- A Power BI dashboard published on the web (needs a paid license). A `.pbix` file with screenshots is optional.

**Would count as a failure, even if it works**

- Any data, code, table name or structure from an employer or a private project in the repository.
- A password, token or service key committed.
- A large, unfinished repository with no README and no dashboard online.
- A project that looks like a copied tutorial, without its own explained decisions.

## Constraints

- Development on a Windows machine with Docker, using a personal GitHub account and Git e-mail.
- About 5 to 6 hours per week; final deadline in March 2027.
- Free cloud tiers only.
- Code, commits, README and dashboard in English.

## Approaches considered

Chosen: **local first, cloud later**. In every option Airflow and dbt run in Docker; what changes is where the data lives and how the dashboard is viewed.

| Approach | Pros | Cons |
| --- | --- | --- |
| All local (Postgres + Metabase) | Simplest, no cost or cloud account | Recruiters only see screenshots; no cloud shown |
| Cloud from the start (BigQuery + Looker Studio) | Dashboard online and cloud on the CV | Heavy setup up front, on top of learning dbt and Airflow |
| **Local first, cloud later** (chosen) | Learn one thing at a time; the local phase is already a complete project; shows dev and prod environments | A bit more work in total |

Why: the deadline is short and the tools are new. The local phase guarantees a deliverable even if the cloud work slips, and the same dbt project gets BigQuery as a second target without a rewrite.

## Stack

| Layer | Tool | Phase |
| --- | --- | --- |
| Orchestration | Apache Airflow (Docker) | 1 |
| Ingestion | Python (requests, pandas) inside Airflow tasks | 1 |
| Development database | PostgreSQL (Docker) | 1 |
| Transformation and tests | dbt Core (dbt-postgres; later dbt-bigquery) | 1 and 2 |
| Production database | Google BigQuery, free tier | 2 |
| Public dashboard | Looker Studio | 2 |
| Version control | Git + GitHub (personal account) | 1 |
| Check automation | GitHub Actions running `dbt build` on sample data (optional) | 2 |

## Source data

Two public ANAC sources, published on the agency's [open data portal](https://www.gov.br/anac/pt-br/acesso-a-informacao/dados-abertos):

| Source | What it has | Use |
| --- | --- | --- |
| VRA (Voo Regular Ativo, active scheduled flights) | One CSV file per month with every scheduled flight in the country: airline, flight number, origin and destination airports, scheduled and actual times, status and justification | Fact table |
| Public aerodrome registry | Code, name, city, state and coordinates of each aerodrome | Airport dimension and map |

Proposed period: from January 2023 to the latest published month, with a monthly load from then on (adjustable).

Known VRA pitfalls, according to [someone who has already processed the files](https://www.tabnews.com.br/GabrielMarcelo/pitch-analisei-794-mil-voos-domesticos-da-anac-com-python-e-postgresql-e-as-10-rotas-que-mais-atrasam-no-brasil-saem-todas-de-guarulhos), to be confirmed during exploration:

- Each month is about 12 MB.
- From October 2024 the times have a fraction of a second.
- The file name has no leading zero in the month, but the folder does.
- Flights at the month boundary sometimes show up in the previous month's file.
- Delays above 24 hours look like recording errors.

These pitfalls are README material: showing how each was handled is part of the project's value.

## Architecture

![A monthly DAG takes the ANAC files all the way to the public dashboard](architecture.png)

The same DAG and the same dbt project serve both environments; only the target changes. The public dashboard reads from BigQuery.

## Data model

One fact table at the lowest grain, **one row per scheduled flight**, surrounded by five dimensions. The airport appears twice, as origin and as destination.

**dbt layers**

1. `raw`: CSVs loaded as they arrive, plus the reference month and the load date.
2. `staging`: one view per source, with fixed types, English names and normalized times.
3. `marts`: the fact and dimensions the dashboard consumes.

**Final tables**

| Table | Grain | Main content |
| --- | --- | --- |
| `fct_flights` | 1 scheduled flight | Dimension keys; scheduled and actual times; flags for flown, canceled and on time; departure and arrival delay in minutes |
| `dim_airline` | 1 airline | ICAO code and name |
| `dim_airport` | 1 aerodrome | ICAO code, name, city, state, country, latitude, longitude |
| `dim_date` | 1 day | Year, month, weekday, national holiday |
| `dim_line_type` | 1 line type | Domestic, international and the other ANAC categories |
| `dim_flight_status` | 1 status | Flown, canceled and the justifications |

**Metrics the dashboard uses**

- Scheduled, flown and canceled flights, and the cancellation rate.
- Average departure and arrival delay, in minutes.
- On-time rate: the rule for "on time" (for example, up to 15 minutes) is documented in the project.

**Modeling rules**

- Incremental load by reference month: when a month is reloaded, its data is replaced entirely (idempotent).
- "Unknown" members in the dimensions: a code that does not exist in the registry falls on a default member, never on a null key. The convention is -1 (not informed), -2 (not applicable) and -3 (not found).
- dbt tests on every final table: unique key, not null, referential integrity from fact to dimension, and accepted values for the flight status.

## Dashboard

Four pages in Looker Studio, all with filters for period, airline and state:

1. **Overview**: flights per day over time; totals of scheduled, flown and canceled.
2. **Airports**: ranking of departures and arrivals per airport, and a map.
3. **Routes**: the busiest origin → destination pairs.
4. **Airlines**: volume and punctuality of each airline, side by side.

## Repository structure

```
anac-flights/
├── docker-compose.yml
├── .env.example          # variables without secrets
├── airflow/
│   └── dags/
│       └── anac_vra_monthly.py
├── ingestion/            # download and raw load (Python)
├── dbt/
│   ├── models/
│   │   ├── staging/
│   │   └── marts/
│   ├── seeds/            # small fixed tables, if needed
│   ├── tests/
│   └── profiles.yml.example   # targets: dev (Postgres) and prod (BigQuery)
├── docs/
│   └── architecture.png
└── README.md
```

## Phases and schedule

Each month ends with something that works and is on GitHub.

**January: local phase, part 1** (detailed in `plan-january.md`)

- [ ] Repository created on the personal account, with the personal e-mail in Git
- [ ] `docker compose up` starts Postgres and Airflow
- [ ] Script to download and raw-load one month of VRA and the aerodrome registry
- [ ] File exploration, confirming the pitfalls listed above
- [ ] dbt staging models

**February: local phase, part 2**

- [ ] Fact and dimensions in dbt, with unknown members
- [ ] dbt tests passing
- [ ] Monthly Airflow DAG: download → load → `dbt build`, idempotent by month
- [ ] Historical load since January 2023
- [ ] README in English with diagram and screenshots (the local phase is now a complete project)

**March: cloud phase**

- [ ] Google Cloud project with BigQuery on the free tier
- [ ] dbt `prod` target pointing to BigQuery
- [ ] DAG also loading into BigQuery
- [ ] Four-page Looker Studio dashboard with a public link
- [ ] Final README, link on the CV and LinkedIn

**After March (optional)**: BTS (US) data in the same model, with airlines, airports and calendar shared between the two countries.

## Decisions left for construction

None of these changes what will be delivered; each is settled during exploration and documented in the README.

- **Flight key**: a combination of airline, flight number, origin and scheduled departure, or another one that proves unique in the data.
- **Airline names**: from VRA itself if the file has them; otherwise a seed with ICAO code and name.
- **Time zone**: confirm whether the VRA times are local or UTC and standardize.
- **Punctuality rule**: the minute threshold for an on-time flight, with the source of the rule cited.
- **Extreme delays**: handling of delays above 24 hours (flag and exclude from averages, without deleting the row).
- **Holidays** in `dim_date`: a fixed list as a seed.
- **BigQuery load**: directly from Python or through a Cloud Storage bucket.
- **Repository**: public from the first commit (recommended, shows the evolution) or only when the local phase is done. Decided: public from the first commit.
