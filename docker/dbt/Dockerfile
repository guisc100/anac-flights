# dbt Core with the PostgreSQL adapter, for local development.
# The adapter is pinned to the 1.11 series so the build is reproducible.
FROM python:3.12-slim

RUN pip install --no-cache-dir "dbt-postgres~=1.11.0"

WORKDIR /usr/app/dbt
ENTRYPOINT ["dbt"]
