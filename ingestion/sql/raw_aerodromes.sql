-- Raw layer for the ANAC public aerodrome registry: every source value kept as text.
-- The registry is a single file that ANAC overwrites, so this table always holds
-- the latest snapshot (the load truncates and reloads it).
-- Safe to run repeatedly.

CREATE TABLE IF NOT EXISTS raw.aerodromes (
    source_file             TEXT        NOT NULL,
    source_updated_on       DATE,
    source_row              INTEGER     NOT NULL,
    loaded_at               TIMESTAMPTZ NOT NULL DEFAULT now(),
    oaci_code               TEXT,
    ciad_code               TEXT,
    aerodrome_name          TEXT,
    municipality            TEXT,
    state                   TEXT,
    served_municipality     TEXT,
    served_state            TEXT,
    latitude_decimal        TEXT,
    longitude_decimal       TEXT,
    latitude_dms            TEXT,
    longitude_dms           TEXT,
    altitude                TEXT,
    day_operation           TEXT,
    night_operation         TEXT,
    registry_status         TEXT,
    registration_valid_until TEXT,
    registration_decree     TEXT,
    decree_link             TEXT
);

COMMENT ON TABLE raw.aerodromes IS
    'ANAC public aerodrome registry as published (latest snapshot only). Values are text; states are full names.';
COMMENT ON COLUMN raw.aerodromes.source_updated_on IS 'Date in the "Atualizado em" banner line of the source file.';
COMMENT ON COLUMN raw.aerodromes.source_row IS 'Position of the row in the source file, starting at 1 after the header.';
