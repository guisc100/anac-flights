# January 2027: local phase, part 1

Goal of the month: a Docker environment that starts with one command, one month of ANAC VRA data loaded raw into PostgreSQL, the files explored and documented, and the first dbt staging models passing their tests.

Each task ends with a command you can run to see it working. Tasks are meant for roughly 1 to 2 hours each, so the month fits the 5 to 6 hours per week budget.

## Decisions to take before or during the month

These are open in `docs/design.md`. Each one is marked with the task where it is settled.

| Decision | Settled in | Default if nothing else is said |
| --- | --- | --- |
| Repository root: this `ANAC` folder, or a new `anac-flights` folder | Task 1 | Use this folder as the repository root and name the repo `anac-flights` on GitHub |
| Flight key (natural key of a flight) | Task 9 | Airline + flight number + origin + scheduled departure, if unique in the data |
| Source of airline names (VRA or seed) | Task 9 | Decided after reading the VRA columns |
| Time zone of the VRA times | Task 9 | Confirm with the aerodrome registry; store as local time with a note |
| Punctuality rule (minutes) | Task 12 | Documented in the README, with the source cited (decided in February) |

## Task list

### 0. Check the machine

- Confirm Docker Desktop is running with the WSL 2 backend and Git is installed.
- Check that the personal GitHub account is ready and that Git uses the personal e-mail.
- Command: `docker run --rm hello-world` prints "Hello from Docker!"

### 1. Create the repository

- Initialize Git in the project root, set the personal name and e-mail in the repo-local config only (`git config user.name` and `git config user.email`), and make the first commit with the existing `docs/` and `CLAUDE.md`.
- Create the public repository `anac-flights` on GitHub from the personal account and push.
- Command: `git log --format='%an <%ae>' -n 1` shows the personal identity, and the repository is visible at `github.com/guisc100/anac-flights`.

### 2. Repository hygiene

- Add `.gitignore` (ignores `.env`, `data/`, `logs/`, `dbt/target/`, `dbt/dbt_packages/`, `airflow/logs/`).
- Add `.env.example` with variable names and no values, and a `README.md` stub with the project goal in one paragraph.
- Command: `git status` shows only the intended files, and `git check-ignore .env` prints `.env`.

### 3. PostgreSQL in Docker Compose

- Create `docker-compose.yml` with one service, `postgres`, using a persistent volume and a healthcheck. Credentials come from `.env` (local copy of `.env.example`).
- Command: `docker compose up -d postgres` then `docker compose exec postgres psql -U anac -d anac -c "select version();"` prints the PostgreSQL version.

### 4. Create the schemas

- Add a SQL init script that creates the `raw`, `staging` and `marts` schemas. It runs once when the volume is created.
- Command: `docker compose exec postgres psql -U anac -d anac -c "\dn"` lists `raw`, `staging` and `marts`.

### 5. Airflow in Docker Compose

- Add one `airflow` service using the official `apache/airflow` image in `standalone` mode (API server, scheduler, DAG processor and triggerer in one container) with the LocalExecutor. Its metadata lives in a separate `airflow` database in the same Postgres. The UI is bound to `127.0.0.1` only, and login is disabled for local use. This is a deliberately small local setup, not a production one.
- Mount `airflow/dags/` and add a placeholder DAG `hello_anac` with one task that prints the date, to prove the DAG folder is mounted.
- Command: `docker compose up -d` then open `http://localhost:8080` and trigger `hello_anac`. The task log shows the print.

### 6. dbt inside the stack

- Add a `dbt/` project with `dbt_project.yml`, a `profiles.yml` that reads the connection from environment variables (no secrets in the file), and a macro so models land in the `staging` and `marts` schemas as named.
- Add a `dbt` service to Compose, built from a small Dockerfile that pins `dbt-postgres` 1.11. It runs on demand with `docker compose run --rm dbt <command>` and does not start with `docker compose up`.
- Command: `docker compose run --rm dbt debug` ends with "All checks passed!".

### 7. Download one month of VRA

- Add an `ingestion` service to Compose (a small Python image with `requests`) that runs on demand, with `ingestion/` and a Git-ignored `data/` folder mounted.
- Write `ingestion/download_vra.py --month YYYY-MM`. Files are published at `https://sistemas.anac.gov.br/dadosabertos/Voos e operações aéreas/Voo Regular Ativo (VRA)/<year>/<MM - Month name>/VRA_<year><month>.csv`. The known trap is confirmed: the folder has a leading zero and a Portuguese name ("03 - Março"), the file name does not ("VRA_20243.csv", "VRA_202411.csv"). The URL is built in one tested function (`ingestion/anac_urls.py`).
- ANAC republishes monthly files, so the download is skipped only when the local size equals the remote size (`--force` overrides). Files are written to a `.part` file first.
- Pick a month with fractional seconds (from October 2024 on), for example 2024-11, and a second month for comparison.
- Command: `docker compose run --rm ingestion python download_vra.py --month 2024-11` prints the file path and size (about 11 MB). Running it again prints "already up to date".
- Unit tests: `docker compose run --rm ingestion python -m unittest discover -s tests -t .`

### 8. Download the aerodrome registry

- `ingestion/download_aerodromes.py` downloads `Aerodromos/Aeródromos Públicos/Lista de aeródromos públicos/AerodromosPublicos.csv` into `data/raw/aerodromes/`. The registry is a single file that ANAC overwrites, so it is always the latest version.
- Command: `docker compose run --rm ingestion python download_aerodromes.py` prints the file path, size and line count.

### 9. Explore the files

- Write a short profiling script or SQL checks for the one-month CSV: encoding, delimiter, header, row count, empty values per column, date and time formats, the fraction-of-second format, and whether the airline name is in the file.
- Check the candidate flight key: count duplicates. Check the time zone question against the aerodrome registry (city and UF).
- Check the month-boundary trap: flights on the first and last day of the month.
- Write the findings in `docs/exploration-notes.md` and update the decision table above.
- Command: the profiling script prints a summary table, and `docs/exploration-notes.md` exists with one section per check.

### 10. Load the raw VRA table

- Write `ingestion/load_raw.py` that loads one month into `raw.vra_flights` with every column as text, plus `ref_month` and `loaded_at`.
- Idempotent by month: in one transaction, delete the rows for `ref_month` and insert the new rows. Run it twice and the counts stay the same.
- Command: `python ingestion/load_raw.py --month 2024-11` run twice, then `select ref_month, count(*) from raw.vra_flights group by 1;` shows one row with the same count each time.

### 11. Load the raw aerodrome table

- Same pattern for `raw.aerodromes`, with a `loaded_at` column.
- Command: `select count(*) from raw.aerodromes;` returns the expected number of rows from task 8.

### 12. dbt sources and staging models

- Declare the two raw tables as sources in `dbt/models/staging/_sources.yml`.
- Create `stg_vra_flights` as a view: correct types, English column names, trimmed text, empty strings to NULL, fraction-of-second times parsed, the decided time zone applied, and the flight key computed.
- Create `stg_aerodromes` as a view: types, upper-case UF and ICAO code.
- Command: `docker compose run --rm dbt run --select staging` reports both views created.

### 13. Staging tests

- Add `not_null` on the key columns of both views, `unique` on the flight key, and `accepted_values` on the flight status column (values as found in task 9).
- Command: `docker compose run --rm dbt test --select staging` reports all tests passing.

### 14. Month close

- Update the README with a "Status" section and a short "How to run one month" section.
- Update the Status in `CLAUDE.md` with the date and what is done.
- Command: `git log --oneline` shows the January commits, and `docker compose down && docker compose up -d && docker compose run --rm dbt run --select staging` works from a clean start.

## Done means

- One command starts the stack (`docker compose up -d`).
- One month loads raw, twice, with the same result.
- Staging views exist and their tests pass.
- Every decision taken in January is written down in `docs/exploration-notes.md` or the README.

## Out of scope for January

- Facts, dimensions, and marts (February).
- The Airflow monthly DAG (February).
- BigQuery and Looker Studio (March).
