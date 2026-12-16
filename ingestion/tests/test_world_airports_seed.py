import csv
import tempfile
import unittest
from pathlib import Path

from build_world_airports_seed import SEED_COLUMNS, build_seed, icao_of, keep_row

HEADER = "ident,type,name,latitude_deg,longitude_deg,municipality,iso_country,scheduled_service\n"


class WorldAirportsSeedTest(unittest.TestCase):
    def test_keep_row_rules(self):
        self.assertTrue(keep_row({"ident": "KJFK", "type": "large_airport", "scheduled_service": "yes"}))
        self.assertTrue(keep_row({"ident": "SCEL", "type": "small_airport", "scheduled_service": "yes"}))
        self.assertFalse(keep_row({"ident": "00AK", "type": "small_airport", "scheduled_service": "no"}))
        self.assertFalse(keep_row({"ident": "KXYZ", "type": "closed", "scheduled_service": "yes"}))
        self.assertFalse(keep_row({"ident": "US-0001", "type": "medium_airport", "scheduled_service": "yes"}))

    def test_icao_code_column_wins_over_ident(self):
        self.assertEqual(icao_of({"ident": "SPIM", "icao_code": "SPJC"}), "SPJC")
        self.assertEqual(icao_of({"ident": "SCEL", "icao_code": ""}), "SCEL")

    def test_build_seed_writes_sorted_trimmed_rows(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "airports.csv"
            source.write_text(
                HEADER
                + "SCEL,large_airport,Arturo Merino,-33.39,-70.78,Santiago,cl,yes\n"
                + "KJFK,large_airport,John F Kennedy,40.64,-73.78,New York,us,yes\n"
                + "00AK,small_airport,Lowell,59.9,-151.7,Anchor Point,US,no\n",
                encoding="utf-8",
            )
            seed = Path(folder) / "out" / "seed.csv"
            self.assertEqual(build_seed(source, seed), 2)
            rows = list(csv.DictReader(open(seed, encoding="utf-8")))
            self.assertEqual(list(rows[0].keys()), SEED_COLUMNS)
            self.assertEqual([r["icao_code"] for r in rows], ["KJFK", "SCEL"])
            self.assertEqual(rows[1]["country_code"], "CL")


if __name__ == "__main__":
    unittest.main()
