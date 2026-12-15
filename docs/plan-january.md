# January 2027: local phase, part 1

Goal of the month: a Docker environment that starts with one command, one month of ANAC VRA data loaded raw into PostgreSQL, the files explored and documented, and the first dbt staging models passing their tests.

Each task ends with a command you can run to see it working. Tasks are meant for roughly 1 to 2 hours each, so the month fits the 5 to 6 hours per week budget.

## Decisions to take before or during the month

These are open in `docs/design.md`. Each one is marked with the task where it is settled.

| Decision | Settled in | Status |
| --- | --- | --- |
| Repository root: this `ANAC` folder | Task 1 | Done |
| Flight key | Task 9 | Findings in `docs/exploration-notes.md`: no natural key is unique; proposed hash of the 12 columns plus a counter |
| Source of airline names | Task 9 | Not in the files; a seed is needed |
| Time zone of the VRA times | Task 9 | Done: Brasília time, per ANAC metadata and confirmed by route durations |
| Punctuality rule (minutes) | Task 12 | Open: proposed 15 minutes, source to cite |
| Unplanned legs and foreign airports | Task 9 | Open: proposed defaults in `docs/exploration-notes.md` |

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

- `ingestion/load_raw_vra.py --month YYYY-MM` loads one month into `raw.vra_flights`. Every source column is stored as text, as it arrives (including the text `null`), plus `ref_month`, `source_file`, `source_updated_on`, `source_row` and `loaded_at`. The table is created by the script (`ingestion/sql/raw_vra_flights.sql`), so it also works on a volume that already exists.
- The header is checked against the expected 12 columns, so a change in the source format stops the load instead of loading misaligned data.
- Idempotent by month: in one transaction, the rows of that `ref_month` are deleted and the file is inserted with `COPY`. Running it twice leaves the same rows.
- Command: `docker compose run --rm ingestion python load_raw_vra.py --month 2024-11` run twice. The second run reports `deleted 79,949 rows, inserted 79,949 rows`. Check with `docker compose exec postgres psql -U anac -d anac -c "select ref_month, count(*) from raw.vra_flights group by 1;"`.

### 11. Load the raw aerodrome table

- `ingestion/load_raw_aerodromes.py` loads the registry into `raw.aerodromes`, all columns as text plus `source_file`, `source_updated_on`, `source_row` and `loaded_at`. The file is Latin-1 (the VRA files are UTF-8), and the header is checked against the expected 18 columns.
- The registry is a single file that ANAC overwrites, so the table holds the latest snapshot: in one transaction it is emptied and loaded again. Running it twice leaves the same rows.
- Command: `docker compose run --rm ingestion python load_raw_aerodromes.py` run twice. The second run reports `deleted 496 rows, inserted 496 rows`, and `select count(*) from raw.aerodromes;` returns 496 (the count changes as ANAC updates the file).

### 12. dbt sources and staging models

- Declare the two raw tables as sources in `dbt/models/staging/_sources.yml`.
- `stg_vra_flights` (view): fixed types, English names, trimmed text, `null` text to NULL, times parsed with a macro that cuts the fraction of a second and turns invalid values into NULL, delays in minutes, and the flags `is_flown`, `is_cancelled`, `is_planned` and `is_delay_outlier` (absolute delay over 1,440 minutes). Times stay in Brasília time without a zone. The flight key is the hash of the reference month and the 12 source columns plus a counter for identical rows (adjustments plan, decisions 1 to 3).
- `stg_aerodromes` (view): types, upper-case ICAO code, numeric coordinates and altitude (decimal comma fixed). States stay as full names until the seed in February.
- Command: `docker compose run --rm dbt run --select staging` reports both views created.

### 13. Staging tests

- `unique` and `not_null` on the flight key and on the aerodrome code, `not_null` on the key columns, and `accepted_values` on the flight status, the line type and the registry status.
- Command: `docker compose run --rm dbt test --select staging` reports all 16 tests passing.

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
