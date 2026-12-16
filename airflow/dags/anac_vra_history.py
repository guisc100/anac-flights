"""One-off history load: every VRA month from `start_month` to `end_month` (inclusive).

reference data -> one task per month (download + raw load, one at a time) -> dbt seed -> run -> test

The months are loaded by a mapped task, so the Airflow UI shows one box per month and a
failed month can be cleared and retried alone. dbt runs once at the end: fct_flights picks
up every month that is new or was reloaded, so the run is as good as one run per month.
Everything is idempotent: running the DAG again re-downloads only files that changed.

Trigger it by hand; the defaults are the project history (January 2023 to October 2026).
"""

import subprocess
from datetime import datetime

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG, Param, get_current_context, task

PYTHON = "/opt/airflow/pipeline-venv/bin/python"
INGESTION_DIR = "/opt/pipeline/ingestion"
INGESTION = f"cd {INGESTION_DIR} && {PYTHON}"
DBT = "cd /opt/pipeline/dbt && /opt/airflow/pipeline-venv/bin/dbt"
MONTH_PATTERN = r"^\d{4}-(0[1-9]|1[0-2])$"


def month_range(start: str, end: str) -> list[str]:
    """Every YYYY-MM from start to end, inclusive."""
    year, month = int(start[:4]), int(start[5:])
    last = (int(end[:4]), int(end[5:]))
    months = []
    while (year, month) <= last:
        months.append(f"{year}-{month:02d}")
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return months


with DAG(
    dag_id="anac_vra_history",
    description="Load a range of ANAC VRA months (history) and model them once",
    schedule=None,
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    params={
        "start_month": Param("2023-01", type="string", pattern=MONTH_PATTERN, description="First month, YYYY-MM"),
        "end_month": Param("2026-10", type="string", pattern=MONTH_PATTERN, description="Last month, YYYY-MM"),
    },
    tags=["anac"],
) as dag:

    @task
    def list_months() -> list[str]:
        params = get_current_context()["params"]
        months = month_range(params["start_month"], params["end_month"])
        if not months:
            raise ValueError("start_month is after end_month")
        return months

    @task(max_active_tis_per_dag=1, retries=2)
    def load_month(month: str) -> str:
        """Download and load one month. One at a time: the portal and the database are shared."""
        for script in ("download_vra.py", "load_raw_vra.py"):
            subprocess.run([PYTHON, script, "--month", month], cwd=INGESTION_DIR, check=True)
        return month

    reference_data = BashOperator(
        task_id="reference_data",
        bash_command=(
            f"{INGESTION} download_aerodromes.py && {INGESTION} download_airlines.py"
            f" && {INGESTION} load_raw_aerodromes.py && {INGESTION} load_raw_airlines.py"
        ),
    )
    dbt_seed = BashOperator(task_id="dbt_seed", bash_command=f"{DBT} seed")
    dbt_run = BashOperator(task_id="dbt_run", bash_command=f"{DBT} run")
    dbt_test = BashOperator(task_id="dbt_test", bash_command=f"{DBT} test")

    loaded = load_month.expand(month=list_months())
    reference_data >> loaded >> dbt_seed >> dbt_run >> dbt_test
