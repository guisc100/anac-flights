"""Profile one downloaded VRA month and the aerodrome registry.

Usage: python profile_sources.py --month 2024-11

Prints the checks behind docs/exploration-notes.md: file structure, empty values,
time formats, month boundary, candidate flight keys, extreme delays, time zone
sanity and how many VRA airports exist in the registry. Standard library only.
"""

import argparse
import csv
import re
import statistics
import sys
from collections import Counter
from datetime import datetime

from download import data_dir
from download_vra import parse_month

NULL_TEXT = {"null", "n/a", "nan", ""}


def read_vra(path):
    with open(path, encoding="utf-8-sig", newline="") as handle:
        banner = handle.readline().strip()
        reader = csv.reader(handle, delimiter=";")
        header = next(reader)
        rows = list(reader)
    return banner, header, rows


def parse_time(text):
    """Parse 'YYYY-MM-DD HH:MM:SS[.fraction]'. 'null' and invalid values give None."""
    try:
        return datetime.strptime(text[:19], "%Y-%m-%d %H:%M:%S")
    except ValueError:
        return None


def section(title):
    print(f"\n=== {title} ===")


def profile_vra(path, year, month):
    banner, header, rows = read_vra(path)
    section("Structure")
    print(f"banner line: {banner!r}")
    print(f"columns: {len(header)}; rows: {len(rows):,}; rows with wrong width: "
          f"{sum(len(r) != len(header) for r in rows)}")

    section("Empty values and distinct counts per column")
    for i, name in enumerate(header):
        values = [r[i] for r in rows]
        empty = sum(v.strip().lower() in NULL_TEXT for v in values)
        distinct = len(set(values))
        line = f"{name:28} empty/null/N-A={empty:<7} distinct={distinct}"
        if distinct <= 12:
            line += f" values={dict(Counter(values).most_common(12))}"
        print(line)

    section("Time formats (digits shown as 9)")
    formats = Counter()
    for i in (6, 7, 8, 9):
        for r in rows:
            formats[(header[i], re.sub(r"\d", "9", r[i]))] += 1
    for (column, shape), count in sorted(formats.items()):
        print(f"{column:18} {shape:32} {count:,}")

    flights = [
        dict(airline=r[0], number=r[1], di=r[2], line=r[3], origin=r[4], dest=r[5],
             sched_dep=parse_time(r[6]), real_dep=parse_time(r[7]),
             sched_arr=parse_time(r[8]), real_arr=parse_time(r[9]), status=r[10])
        for r in rows
    ]

    section("Scheduled time missing (unplanned legs)")
    print(Counter((f["status"], f["sched_dep"] is None) for f in flights))

    section("Month boundary")
    for label, key in (("scheduled departure", "sched_dep"), ("real departure", "real_dep")):
        months = Counter((f[key].year, f[key].month) for f in flights if f[key])
        print(f"{label}: {dict(sorted(months.items()))}")

    section("Candidate flight keys (rows beyond the first per key, scheduled legs only)")
    scheduled = [f for f in flights if f["sched_dep"]]
    candidates = {
        "airline+number+origin+sched_dep": lambda f: (f["airline"], f["number"], f["origin"], f["sched_dep"]),
        "+destination": lambda f: (f["airline"], f["number"], f["origin"], f["dest"], f["sched_dep"]),
        "+real_dep": lambda f: (f["airline"], f["number"], f["origin"], f["dest"], f["sched_dep"], f["real_dep"]),
    }
    for label, key in candidates.items():
        counts = Counter(key(f) for f in scheduled)
        print(f"{label:34} duplicates={sum(c - 1 for c in counts.values() if c > 1)}")
    identical = Counter(tuple(r) for r in rows)
    print(f"{'fully identical rows':34} duplicates={sum(c - 1 for c in identical.values() if c > 1)}")

    section("Delays in minutes (real minus scheduled, flown legs with both times)")
    for label, real, plan in (("departure", "real_dep", "sched_dep"), ("arrival", "real_arr", "sched_arr")):
        delays = sorted((f[real] - f[plan]).total_seconds() / 60 for f in flights if f[real] and f[plan])
        print(f"{label}: n={len(delays):,} min={delays[0]:.0f} median={statistics.median(delays):.0f} "
              f"max={delays[-1]:.0f} |delay|>1440={sum(abs(d) > 1440 for d in delays)} "
              f"|delay|>600={sum(abs(d) > 600 for d in delays)}")

    section("Time zone sanity: scheduled duration (minutes) of the same route in both directions")
    for a, b in (("SBGR", "SBEG"), ("SBEG", "SBGR"), ("SBBR", "SBEG"), ("SBEG", "SBBR")):
        durations = [(f["sched_arr"] - f["sched_dep"]).total_seconds() / 60 for f in scheduled
                     if f["origin"] == a and f["dest"] == b and f["sched_arr"]]
        median = statistics.median(durations) if durations else None
        print(f"{a} -> {b}: n={len(durations)} median={median}")
    hours = Counter(f["sched_dep"].hour for f in scheduled)
    print("scheduled departures per hour:", [hours[h] for h in range(24)])

    section("Other checks")
    print(f"origin == destination: {sum(f['origin'] == f['dest'] for f in flights)}")
    print(f"non-numeric flight numbers: {sum(not f['number'].isdigit() for f in flights)}")
    print(f"codes already using -1/-2/-3: "
          f"{sum(f[k] in ('-1', '-2', '-3') for f in flights for k in ('di', 'line', 'airline', 'number'))}")
    return {f["origin"] for f in flights} | {f["dest"] for f in flights}, len(flights), flights


def profile_aerodromes(path, vra_airports, flights):
    # The registry file is Latin-1 (no BOM), unlike the UTF-8 VRA files.
    with open(path, encoding="latin-1", newline="") as handle:
        banner = handle.readline().strip()
        reader = csv.reader(handle, delimiter=";")
        header = next(reader)
        rows = list(reader)

    section("Aerodrome registry")
    print(f"banner line: {banner!r}")
    print(f"columns: {len(header)}; rows: {len(rows):,}")
    codes = [r[0] for r in rows]
    print(f"distinct codes: {len(set(codes)):,}")
    for i, name in enumerate(header):
        values = [r[i] for r in rows]
        print(f"{name:22} empty={sum(not v.strip() for v in values):<5} distinct={len(set(values))}")
    states = sorted({r[4] for r in rows if r[4]})
    print(f"state values (full names, not 2-letter codes): {len(states)} e.g. {states[:3]}")

    section("VRA airports missing from the registry")
    registry = set(codes)
    missing = {a for a in vra_airports if a not in registry}
    touched = sum(f["origin"] in missing or f["dest"] in missing for f in flights)
    print(f"VRA airports: {len(vra_airports)}; in registry: {len(vra_airports) - len(missing)}; "
          f"missing: {len(missing)}")
    print(f"flights touching a missing airport: {touched:,} of {len(flights):,}")
    print("missing code prefixes:", dict(Counter(a[:2] for a in missing).most_common(10)))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--month", required=True, type=parse_month, metavar="YYYY-MM")
    args = parser.parse_args()
    year, month = args.month

    vra_path = data_dir() / "raw" / "vra" / f"vra_{year}-{month:02d}.csv"
    registry_path = data_dir() / "raw" / "aerodromes" / "aerodromes_public.csv"
    for path in (vra_path, registry_path):
        if not path.exists():
            print(f"Missing {path}. Run the download scripts first.", file=sys.stderr)
            return 1

    airports, _, flights = profile_vra(vra_path, year, month)
    profile_aerodromes(registry_path, airports, flights)
    return 0


if __name__ == "__main__":
    sys.exit(main())
