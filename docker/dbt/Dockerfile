# dbt Core with the PostgreSQL adapter, for local development.
# dbt-core and the adapter are both pinned to the 1.11 series so the build is
# reproducible and never picks up a pre-release.
FROM python:3.12-slim

# git is required by `dbt debug` and by `dbt deps` for packages hosted on GitHub.
RUN apt-get update \
    && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir "dbt-core~=1.11.0" "dbt-postgres~=1.11.0"

WORKDIR /usr/app/dbt
ENTRYPOINT ["dbt"]
