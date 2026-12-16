"""Load the downloaded ANAC airline lists into raw.airlines.

Usage: python load_raw_airlines.py

Each list (national, foreign) is replaced as a whole in one transaction, so running
the script twice leaves the same rows. Only ICAO code, legal name, service type and
active status are loaded; the lists also hold company addresses, phones and e-mails,
which the project does not need.
"""

import csv
import re
import sys
from datetime import date
from pathlib import Path

from anac_urls import AIRLINE_LISTS
from download import data_dir

SQL_FILE = Path(__file__).parent / "sql" / "raw_airlines.sql"

ENCODING = "utf-8-sig"  # UTF-8 with BOM, like the VRA files

EXPECTED_HEADER = [
    "ICAO", "Estrangeira", "Razao", "Servico", "Endereco", "Cidade", "UF", "CEP",
    "Telefone", "Email", "Instrumento", "Data", "Ativa",
]
# Positions in the source row of the columns that are kept.
KEPT_POSITIONS = {"icao_code": 0, "legal_name": 2, "service_type": 3, "active_status": 12}
TABLE_COLUMNS = [
    "source_list", "source_file", "source_updated_on", "source_row",
    "icao_code", "legal_name", "service_type", "active_status",
]


def read_list(path: Path) -> tuple[date | None, list[list[str]]]:
    """Read one airline list. Returns (date in the banner line, data rows)."""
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


def build_rows(rows, source_list: str, source_file: str, updated_on: date | None):
    """Keep only the needed columns and prefix them with the control columns."""
    for number, row in enumerate(rows, start=1):
        kept = [row[position] for position in KEPT_POSITIONS.values()]
        yield (source_list, source_file, updated_on, number, *kept)


def load_list(connection, source_list: str, path: Path) -> tuple[int, int]:
    """Replace the rows of one list. Returns (deleted, inserted)."""
    updated_on, rows = read_list(path)
    columns = ", ".join(TABLE_COLUMNS)

    with connection.transaction():
        with connection.cursor() as cursor:
            cursor.execute(SQL_FILE.read_text(encoding="utf-8"))
            cursor.execute("DELETE FROM raw.airlines WHERE source_list = %s", (source_list,))
            deleted = cursor.rowcount
            with cursor.copy(f"COPY raw.airlines ({columns}) FROM STDIN") as copy:
                for row in build_rows(rows, source_list, path.name, updated_on):
                    copy.write_row(row)
    return deleted, len(rows)


def main() -> int:
    paths = {kind: data_dir() / "raw" / "airlines" / f"airlines_{kind}.csv" for kind in AIRLINE_LISTS}
    missing = [path for path in paths.values() if not path.exists()]
    if missing:
        print(f"Missing {missing[0]}. Run download_airlines.py first.", file=sys.stderr)
        return 1

    from db import connect  # imported here so the unit tests do not need a database driver

    with connect() as connection:
        for kind, path in paths.items():
            deleted, inserted = load_list(connection, kind, path)
            print(f"{kind}: deleted {deleted:,} rows, inserted {inserted:,} rows into raw.airlines")
    return 0


if __name__ == "__main__":
    sys.exit(main())
