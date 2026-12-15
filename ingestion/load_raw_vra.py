"""Load one downloaded VRA month into raw.vra_flights.

Usage: python load_raw_vra.py --month 2024-11

Idempotent by month: in one transaction, the rows of that reference month are
deleted and the file is inserted again. Running it twice leaves the same rows.
"""

import argparse
import csv
import re
import sys
from datetime import date
from pathlib import Path

from download import data_dir
from download_vra import parse_month

SQL_FILE = Path(__file__).parent / "sql" / "raw_vra_flights.sql"

EXPECTED_HEADER = [
    "ICAO Empresa Aérea", "Número Voo", "Código Autorização (DI)", "Código Tipo Linha",
    "ICAO Aeródromo Origem", "ICAO Aeródromo Destino",
    "Partida Prevista", "Partida Real", "Chegada Prevista", "Chegada Real",
    "Situação Voo", "Código Justificativa",
]

SOURCE_COLUMNS = [
    "icao_airline", "flight_number", "di_code", "line_type_code",
    "origin_icao", "destination_icao",
    "scheduled_departure", "actual_departure", "scheduled_arrival", "actual_arrival",
    "flight_status", "justification_code",
]
CONTROL_COLUMNS = ["ref_month", "source_file", "source_updated_on", "source_row"]


def read_vra_file(path: Path) -> tuple[date | None, list[list[str]]]:
    """Read a VRA CSV. Returns (date in the banner line, data rows).

    The file is UTF-8 with BOM; line 1 is "Atualizado em: YYYY-MM-DD" and the
    header is line 2. A header that differs from the expected 12 columns stops
    the load, so a change in the source format never loads silently misaligned data.
    """
    with open(path, encoding="utf-8-sig", newline="") as handle:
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


def build_rows(rows, ref_month: date, source_file: str, updated_on: date | None):
    """Prefix each source row with the control columns."""
    for number, row in enumerate(rows, start=1):
        yield (ref_month, source_file, updated_on, number, *row)


def load_month(connection, path: Path, ref_month: date) -> tuple[int, int]:
    """Replace the rows of ref_month with the file contents. Returns (deleted, inserted)."""
    updated_on, rows = read_vra_file(path)
    columns = ", ".join(CONTROL_COLUMNS + SOURCE_COLUMNS)

    with connection.transaction():
        with connection.cursor() as cursor:
            cursor.execute(SQL_FILE.read_text(encoding="utf-8"))
            cursor.execute("DELETE FROM raw.vra_flights WHERE ref_month = %s", (ref_month,))
            deleted = cursor.rowcount
            with cursor.copy(f"COPY raw.vra_flights ({columns}) FROM STDIN") as copy:
                for row in build_rows(rows, ref_month, path.name, updated_on):
                    copy.write_row(row)
    return deleted, len(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--month", required=True, type=parse_month, metavar="YYYY-MM")
    args = parser.parse_args()
    year, month = args.month

    path = data_dir() / "raw" / "vra" / f"vra_{year}-{month:02d}.csv"
    if not path.exists():
        print(f"Missing {path}. Run download_vra.py first.", file=sys.stderr)
        return 1

    from db import connect  # imported here so the unit tests do not need a database driver

    with connect() as connection:
        deleted, inserted = load_month(connection, path, date(year, month, 1))
    print(f"{year}-{month:02d}: deleted {deleted:,} rows, inserted {inserted:,} rows into raw.vra_flights")
    return 0


if __name__ == "__main__":
    sys.exit(main())
