"""Download the ANAC airline lists (national and foreign) into data/raw/airlines/.

Usage: python download_airlines.py [--force]
"""

import argparse
import sys

from anac_urls import AIRLINE_LISTS, airlines_csv_url
from download import data_dir, download_file


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="download even if the file is up to date")
    args = parser.parse_args()

    status = 0
    for kind in AIRLINE_LISTS:
        destination = data_dir() / "raw" / "airlines" / f"airlines_{kind}.csv"
        try:
            size, downloaded = download_file(airlines_csv_url(kind), destination, force=args.force)
        except FileNotFoundError as error:
            print(error, file=sys.stderr)
            status = 1
            continue
        with open(destination, "rb") as handle:
            lines = sum(1 for _ in handle)
        action = "downloaded" if downloaded else "already up to date"
        print(f"{action}: {destination} ({size:,} bytes, {lines:,} lines)")
    return status


if __name__ == "__main__":
    sys.exit(main())
