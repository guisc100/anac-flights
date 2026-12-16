# Airflow with a separate Python environment for the pipeline tools (dbt and the
# ingestion scripts). Airflow pins its own dependency versions, so dbt lives in a
# virtual environment of its own and DAG tasks call it by path: no version conflicts.
FROM apache/airflow:3.4.1

RUN python -m venv /opt/airflow/pipeline-venv \
    && /opt/airflow/pipeline-venv/bin/pip install --no-cache-dir \
        "dbt-core~=1.11.0" "dbt-postgres~=1.11.0" \
        "requests>=2.32,<3" "psycopg[binary]>=3.2,<4"
