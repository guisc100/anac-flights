# ANAC: project context

Public portfolio project on GitHub: a pipeline from Brazilian flight data (ANAC open data) to a star schema and a public dashboard. Goal: land a first international remote role (Analytics Engineer / Data Engineer).

Full design: `docs/design.md`. January plan: `docs/plan-january.md`.

## Closed decisions
- Source: ANAC VRA (Voo Regular Ativo, monthly CSV) + public aerodrome registry. BTS (US) only as an optional extension after Mar/2027.
- Dashboard questions: flights per day, airports and routes with the most departures/arrivals, airlines (volume and punctuality).
- Approach: local first (Docker: Airflow + Postgres + dbt), cloud later (dbt prod target on BigQuery + public Looker Studio).
- Fact `fct_flights` with 1 row per scheduled flight; dimensions airline, airport (origin/destination), date, line type, status; "unknown" members in the dimensions (-1/-2/-3 convention).
- Incremental, idempotent monthly load by reference month; dbt tests on every final table.
- Schedule: Jan (environment + ingestion + staging), Feb (marts + tests + DAG + history since 2023 + README), Mar (BigQuery + Looker Studio + final README).
- Repository `anac-flights`, public from the first commit; all content in English.

## Rules
- Public data only. No data, code, table names or structures from any employer or private project.
- Personal account and e-mail on GitHub and Git. No secrets committed (local `.env`, `.env.example` without values).
- Code, names, commits, README and dashboard in English.
- About 5 to 6 hours per week; small scope, finished before expanding.

## Status
- 2026-12-15: January phase complete. All 14 tasks of `docs/plan-january.md` verified locally, including a clean start from `docker compose down -v` (Postgres, Airflow with a placeholder DAG, dbt, download and raw load of one VRA month and the aerodrome registry, staging views with 16 passing tests). All 10 decisions of `docs/adjustments-plan.md` settled. Next: February (star schema, monthly DAG, history since 2023).
- 2026-12-16: February started. Seeds (world airports, states, airline display names), `raw.airlines`/`stg_airlines`, dimensions (`dim_airline`, `dim_airport`, `dim_line_type`, `dim_flight_status`, `dim_date`, `dim_delay_band`) and the incremental `fct_flights` are built and tested. Next: monthly Airflow DAG, history since 2023, README update.
- 2026-12-16 (later): monthly DAG `anac_vra_monthly` and history DAG `anac_vra_history` work in Airflow (own image with a pipeline venv for dbt and ingestion); history 2023-01 to 2026-10 loaded and verified (46 months, 3,824,874 rows in `fct_flights`). Next: README screenshots, final checks, then March (BigQuery + Looker Studio).
