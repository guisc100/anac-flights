"""Download the ANAC public aerodrome registry into data/raw/aerodromes/.

Usage: python download_aerodromes.py [--force]
"""

import argparse
import sys

from anac_urls import aerodromes_csv_url
from download import data_dir, download_file


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--force", action="store_true", help="download even if the file is up to date")
    args = parser.parse_args()

    destination = data_dir() / "raw" / "aerodromes" / "aerodromes_public.csv"

    try:
        size, downloaded = download_file(aerodromes_csv_url(), destination, force=args.force)
    except FileNotFoundError as error:
        print(error, file=sys.stderr)
        return 1

    with open(destination, "rb") as handle:
        lines = sum(1 for _ in handle)

    action = "downloaded" if downloaded else "already up to date"
    print(f"{action}: {destination} ({size:,} bytes, {lines:,} lines)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
