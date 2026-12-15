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
- 2026-12-15: design written; January plan in `docs/plan-january.md` (14 tasks). Tasks 0 to 6 done and verified locally (Docker, repository, hygiene, Postgres, schemas, Airflow with placeholder DAG, dbt). Tasks 7 and 8 (download scripts) verified. Task 9 (exploration) done: findings and proposed decisions in `docs/exploration-notes.md`. Task 10 (raw load of the VRA month) verified. Open decisions are tracked in `docs/adjustments-plan.md` and settled one at a time. Task 11 (raw load of the aerodrome registry) verified. Decisions 1 to 3 of `docs/adjustments-plan.md` settled. Tasks 12 and 13 (dbt staging models and tests) verified. Task 14 (month close): README with the run-one-month steps written, awaiting a clean-start run. Next: February (star schema, remaining decisions of the adjustments plan, monthly DAG, history).
