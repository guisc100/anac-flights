-- Raw layer for the ANAC VRA files: every source value is kept as text, exactly
-- as it arrives (including the text 'null'). Types are fixed later, in dbt staging.
-- Safe to run repeatedly.

CREATE TABLE IF NOT EXISTS raw.vra_flights (
    ref_month           DATE        NOT NULL,
    source_file         TEXT        NOT NULL,
    source_updated_on   DATE,
    source_row          INTEGER     NOT NULL,
    loaded_at           TIMESTAMPTZ NOT NULL DEFAULT now(),
    icao_airline        TEXT,
    flight_number       TEXT,
    di_code             TEXT,
    line_type_code      TEXT,
    origin_icao         TEXT,
    destination_icao    TEXT,
    scheduled_departure TEXT,
    actual_departure    TEXT,
    scheduled_arrival   TEXT,
    actual_arrival      TEXT,
    flight_status       TEXT,
    justification_code  TEXT
);

CREATE INDEX IF NOT EXISTS ix_vra_flights_ref_month ON raw.vra_flights (ref_month);

COMMENT ON TABLE raw.vra_flights IS
    'ANAC VRA (Voo Regular Ativo) rows as published, one per leg per file. Reloading a month replaces all rows of that ref_month.';
COMMENT ON COLUMN raw.vra_flights.ref_month IS 'First day of the month of the source file (the file month, not the flight date).';
COMMENT ON COLUMN raw.vra_flights.source_updated_on IS 'Date in the "Atualizado em" banner line of the source file.';
COMMENT ON COLUMN raw.vra_flights.source_row IS 'Position of the row in the source file, starting at 1 after the header.';
