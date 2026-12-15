# anac-flights

A data pipeline that turns the monthly flight files published by ANAC (the Brazilian civil aviation authority) into a star schema and a public dashboard about air traffic and punctuality in Brazil.

> **Status:** work in progress. The local environment is being built first (Docker, PostgreSQL, Airflow, dbt); BigQuery and the public Looker Studio dashboard come later.

## What it will answer

- How many flights are there per day?
- Which airports and routes have the most departures and arrivals?
- Which airlines fly the most, and how punctual is each one?

## Planned stack

| Layer | Tool |
| --- | --- |
| Orchestration | Apache Airflow (Docker) |
| Ingestion | Python |
| Development database | PostgreSQL |
| Transformation and tests | dbt Core |
| Production database | Google BigQuery (free tier) |
| Dashboard | Looker Studio |

## Documentation

- [Design](docs/design.md): goals, data model, architecture and schedule.
- [January plan](docs/plan-january.md): the first month of implementation, task by task.

## Data

Public open data from ANAC: the monthly VRA (Voo Regular Ativo) files and the public aerodrome registry. No private data is used.

## How to run

Coming soon.
