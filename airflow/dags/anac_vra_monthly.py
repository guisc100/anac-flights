"""Monthly pipeline for one ANAC VRA reference month.

download reference data -> load reference data -> download VRA month -> load raw VRA
-> dbt seed -> dbt run -> dbt test

Every step is idempotent, so a month can be rerun at any time:
  * downloads skip files that are already up to date,
  * raw loads delete the month and load it again in one transaction,
  * fct_flights reloads only months that are new or were reloaded in raw.

Which month: the run parameter `ref_month` (YYYY-MM) when given, otherwise two months
before the scheduled run date. ANAC publishes a month some weeks after it ends (in early
December the latest file was October), so the run on the 1st of December takes October.
To load history, trigger the DAG by hand with a `ref_month` for each month.
"""

from datetime import datetime

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG, Param

INGESTION = "cd /opt/pipeline/ingestion && /opt/airflow/pipeline-venv/bin/python"
DBT = "cd /opt/pipeline/dbt && /opt/airflow/pipeline-venv/bin/dbt"
REF_MONTH = "{{ params.ref_month or (data_interval_start or run_after).subtract(months=2).format('YYYY-MM') }}"

with DAG(
    dag_id="anac_vra_monthly",
    description="Download, load and model one ANAC VRA month",
    schedule="@monthly",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    params={
        "ref_month": Param(
            "",
            type="string",
            description="Reference month as YYYY-MM. Empty means two months before the run date.",
        )
    },
    tags=["anac"],
) as dag:
    download_reference = BashOperator(
        task_id="download_reference_data",
        bash_command=f"{INGESTION} download_aerodromes.py && {INGESTION} download_airlines.py",
    )
    load_reference = BashOperator(
        task_id="load_reference_data",
        bash_command=f"{INGESTION} load_raw_aerodromes.py && {INGESTION} load_raw_airlines.py",
    )
    download_vra = BashOperator(
        task_id="download_vra_month",
        bash_command=f"{INGESTION} download_vra.py --month {REF_MONTH}",
    )
    load_vra = BashOperator(
        task_id="load_raw_vra_month",
        bash_command=f"{INGESTION} load_raw_vra.py --month {REF_MONTH}",
    )
    dbt_seed = BashOperator(task_id="dbt_seed", bash_command=f"{DBT} seed")
    dbt_run = BashOperator(task_id="dbt_run", bash_command=f"{DBT} run")
    dbt_test = BashOperator(task_id="dbt_test", bash_command=f"{DBT} test")

    (
        download_reference
        >> load_reference
        >> download_vra
        >> load_vra
        >> dbt_seed
        >> dbt_run
        >> dbt_test
    )
