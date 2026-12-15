"""Download one month of the ANAC VRA file into data/raw/vra/.

Usage: python download_vra.py --month 2024-11 [--force]
"""

import argparse
import sys

from anac_urls import vra_csv_url
from download import data_dir, download_file


def parse_month(text: str) -> tuple[int, int]:
    """Parse "YYYY-MM" into (year, month)."""
    try:
        year_text, month_text = text.split("-")
        year, month = int(year_text), int(month_text)
    except ValueError:
        raise argparse.ArgumentTypeError(f"expected YYYY-MM, got {text!r}")
    if not 1 <= month <= 12 or year < 2000:
        raise argparse.ArgumentTypeError(f"invalid month: {text!r}")
    return year, month


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--month", required=True, type=parse_month, metavar="YYYY-MM")
    parser.add_argument("--force", action="store_true", help="download even if the file is up to date")
    args = parser.parse_args()

    year, month = args.month
    url = vra_csv_url(year, month)
    # Stored with a zero-padded month so file names sort and read unambiguously.
    destination = data_dir() / "raw" / "vra" / f"vra_{year}-{month:02d}.csv"

    try:
        size, downloaded = download_file(url, destination, force=args.force)
    except FileNotFoundError as error:
        print(error, file=sys.stderr)
        return 1

    action = "downloaded" if downloaded else "already up to date"
    print(f"{action}: {destination} ({size:,} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
