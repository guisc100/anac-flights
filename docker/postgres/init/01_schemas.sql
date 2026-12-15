-- Creates the three warehouse layers used by dbt.
-- Runs once, when the Postgres volume is created for the first time.
-- Safe to run again: every statement is idempotent.

CREATE SCHEMA IF NOT EXISTS raw;
CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS marts;

COMMENT ON SCHEMA raw     IS 'Source files loaded as they arrive, plus reference month and load timestamp.';
COMMENT ON SCHEMA staging IS 'dbt views: one per source, with fixed types and English names.';
COMMENT ON SCHEMA marts   IS 'dbt tables: the star schema consumed by the dashboard.';
