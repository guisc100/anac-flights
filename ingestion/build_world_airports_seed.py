"""Build the world-airports seed from the OurAirports open dataset (public domain).

Downloads airports.csv into data/raw/world_airports/ and writes a trimmed copy to
dbt/seeds/world_airports.csv: only airports with a 4-letter ICAO code that are
large/medium airports or have scheduled service, so the seed stays small enough
to commit (a few thousand rows instead of ~80,000).

Usage: python build_world_airports_seed.py [--force] [--seed-path PATH]
"""

import argparse
import csv
import re
import sys
from pathlib import Path

from download import data_dir, download_file

SOURCE_URL = "https://davidmegginson.github.io/ourairports-data/airports.csv"
ICAO_PATTERN = re.compile(r"^[A-Z]{4}$")
KEPT_TYPES = {"large_airport", "medium_airport"}
SEED_COLUMNS = [
    "icao_code",
    "airport_name",
    "municipality",
    "country_code",
    "latitude",
    "longitude",
    "airport_type",
]


def icao_of(row: dict) -> str:
    """The official ICAO code: the icao_code column, falling back to ident (e.g. Lima is ident SPIM, ICAO SPJC)."""
    return ((row.get("icao_code") or "").strip() or (row.get("ident") or "").strip()).upper()


def keep_row(row: dict) -> bool:
    """True when the row has a 4-letter ICAO code and is large/medium or has scheduled service."""
    if not ICAO_PATTERN.match(icao_of(row)):
        return False
    if row.get("type") == "closed":
        return False
    return row.get("type") in KEPT_TYPES or row.get("scheduled_service") == "yes"


def to_seed_row(row: dict) -> dict:
    return {
        "icao_code": icao_of(row),
        "airport_name": (row.get("name") or "").strip(),
        "municipality": (row.get("municipality") or "").strip(),
        "country_code": (row.get("iso_country") or "").strip().upper(),
        "latitude": (row.get("latitude_deg") or "").strip(),
        "longitude": (row.get("longitude_deg") or "").strip(),
        "airport_type": (row.get("type") or "").strip(),
    }


def build_seed(source: Path, seed_path: Path) -> int:
    rows = []
    with open(source, newline="", encoding="utf-8") as handle:
        for row in csv.DictReader(handle):
            if keep_row(row):
                rows.append(to_seed_row(row))
    rows.sort(key=lambda r: r["icao_code"])
    seed_path.parent.mkdir(parents=True, exist_ok=True)
    with open(seed_path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=SEED_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return len(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="download even if the file is up to date")
    parser.add_argument("--seed-path", default="/seeds/world_airports.csv")
    args = parser.parse_args()

    source = data_dir() / "raw" / "world_airports" / "airports.csv"
    size, downloaded = download_file(SOURCE_URL, source, force=args.force)
    print(f"{'downloaded' if downloaded else 'already up to date'}: {source} ({size:,} bytes)")

    count = build_seed(source, Path(args.seed_path))
    print(f"seed written: {args.seed_path} ({count:,} airports)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
