"""Placeholder DAG that proves the DAG folder is mounted and Airflow can run a task.

It is replaced by the monthly ANAC DAG in February.
"""

from datetime import datetime

from airflow.sdk import dag, task


@dag(
    dag_id="hello_anac",
    schedule=None,
    start_date=datetime(2026, 1, 1),
    catchup=False,
    tags=["anac", "setup"],
)
def hello_anac():
    @task
    def say_hello():
        print(f"Hello from anac-flights at {datetime.now().isoformat()}")

    say_hello()


hello_anac()
