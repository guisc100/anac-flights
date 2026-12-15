"""Load the downloaded aerodrome registry into raw.aerodromes.

Usage: python load_raw_aerodromes.py

The registry is one file that ANAC overwrites, so the table always holds the
latest snapshot: in one transaction it is truncated and loaded again. Running it
twice leaves the same rows.
"""

import csv
import re
import sys
from datetime import date
from pathlib import Path

from download import data_dir

SQL_FILE = Path(__file__).parent / "sql" / "raw_aerodromes.sql"

# The registry file is Latin-1 without BOM, unlike the UTF-8 VRA files.
ENCODING = "latin-1"

EXPECTED_HEADER = [
    "Código OACI", "CIAD", "Nome", "Município", "UF", "Município Servido", "UF Servido",
    "LATGEOPOINT", "LONGEOPOINT", "Latitude", "Longitude", "Altitude",
    "Operação Diurna", "Operação Noturna", "Situação",
    "Validade do Registro", "Portaria de Registro", "Link Portaria",
]

SOURCE_COLUMNS = [
    "oaci_code", "ciad_code", "aerodrome_name", "municipality", "state",
    "served_municipality", "served_state", "latitude_decimal", "longitude_decimal",
    "latitude_dms", "longitude_dms", "altitude", "day_operation", "night_operation",
    "registry_status", "registration_valid_until", "registration_decree", "decree_link",
]
CONTROL_COLUMNS = ["source_file", "source_updated_on", "source_row"]


def read_registry(path: Path) -> tuple[date | None, list[list[str]]]:
    """Read the registry CSV. Returns (date in the banner line, data rows).

    A header that differs from the expected 18 columns stops the load.
    """
    with open(path, encoding=ENCODING, newline="") as handle:
        banner = handle.readline()
        reader = csv.reader(handle, delimiter=";")
        header = next(reader, None)
        if header != EXPECTED_HEADER:
            raise ValueError(f"Unexpected header in {path.name}: {header}")
        rows = list(reader)

    match = re.search(r"(\d{4}-\d{2}-\d{2})", banner)
    updated_on = date.fromisoformat(match.group(1)) if match else None

    bad = [i for i, row in enumerate(rows, start=1) if len(row) != len(EXPECTED_HEADER)]
    if bad:
        raise ValueError(f"{len(bad)} rows with the wrong number of columns, first at row {bad[0]}")
    return updated_on, rows


def build_rows(rows, source_file: str, updated_on: date | None):
    """Prefix each source row with the control columns."""
    for number, row in enumerate(rows, start=1):
        yield (source_file, updated_on, number, *row)


def load_registry(connection, path: Path) -> tuple[int, int]:
    """Replace the table contents with the file contents. Returns (deleted, inserted)."""
    updated_on, rows = read_registry(path)
    columns = ", ".join(CONTROL_COLUMNS + SOURCE_COLUMNS)

    with connection.transaction():
        with connection.cursor() as cursor:
            cursor.execute(SQL_FILE.read_text(encoding="utf-8"))
            cursor.execute("DELETE FROM raw.aerodromes")
            deleted = cursor.rowcount
            with cursor.copy(f"COPY raw.aerodromes ({columns}) FROM STDIN") as copy:
                for row in build_rows(rows, path.name, updated_on):
                    copy.write_row(row)
    return deleted, len(rows)


def main() -> int:
    path = data_dir() / "raw" / "aerodromes" / "aerodromes_public.csv"
    if not path.exists():
        print(f"Missing {path}. Run download_aerodromes.py first.", file=sys.stderr)
        return 1

    from db import connect  # imported here so the unit tests do not need a database driver

    with connect() as connection:
        deleted, inserted = load_registry(connection, path)
    print(f"deleted {deleted:,} rows, inserted {inserted:,} rows into raw.aerodromes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
