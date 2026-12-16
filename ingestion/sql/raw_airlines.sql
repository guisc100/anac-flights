-- Raw layer for the ANAC airline lists (national and foreign): source values kept as text.
-- Only the columns the project needs are loaded. The lists also carry addresses, phone
-- numbers and e-mails of the companies; those are deliberately left out.
-- Each list is a file that ANAC overwrites, so a load replaces all rows of that list.
-- Safe to run repeatedly.

CREATE TABLE IF NOT EXISTS raw.airlines (
    source_list             TEXT        NOT NULL,   -- 'national' or 'foreign'
    source_file             TEXT        NOT NULL,
    source_updated_on       DATE,
    source_row              INTEGER     NOT NULL,
    loaded_at               TIMESTAMPTZ NOT NULL DEFAULT now(),
    icao_code               TEXT,
    legal_name              TEXT,
    service_type            TEXT,
    active_status           TEXT
);
