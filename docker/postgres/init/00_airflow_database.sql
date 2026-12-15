-- Creates the database that holds Airflow's own metadata (DAG runs, task states).
-- It is separate from the warehouse database so that dbt and Airflow never mix.
-- Runs once, when the Postgres volume is first created. \gexec makes it idempotent.

SELECT 'CREATE DATABASE airflow'
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = 'airflow')\gexec
