import tempfile
import unittest
from datetime import date
from pathlib import Path

from load_raw_airlines import EXPECTED_HEADER, build_rows, read_list

ROW = ["PLM", "EB", "WAMOS AIR S.A.", "ESTRANGEIRA REGULAR", "RUA X, 1", "SÃO JOSÉ", "PR",
       "83.005-170", "(41) 99999-9999", "a@b.com", "Portaria 1", "12/18/2025 12:00:00 AM", "ATIVA"]


def write_file(directory: str, header: list[str], rows: list[list[str]]) -> Path:
    path = Path(directory) / "airlines_test.csv"
    lines = ["Atualizado em: 2026-12-16"] + [";".join(f'"{v}"' for v in line) for line in [header] + rows]
    path.write_bytes(("\r\n".join(lines) + "\r\n").encode("utf-8-sig"))
    return path


class ReadListTest(unittest.TestCase):
    def test_reads_bom_accents_and_banner(self):
        with tempfile.TemporaryDirectory() as directory:
            updated_on, rows = read_list(write_file(directory, EXPECTED_HEADER, [ROW]))
        self.assertEqual(updated_on, date(2026, 12, 16))
        self.assertEqual(rows[0][5], "SÃO JOSÉ")

    def test_changed_header_is_rejected(self):
        header = EXPECTED_HEADER[:-1] + ["Outra"]
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                read_list(write_file(directory, header, [ROW]))


class BuildRowsTest(unittest.TestCase):
    def test_keeps_only_needed_columns_and_drops_contact_data(self):
        built = list(build_rows([ROW], "foreign", "airlines_foreign.csv", date(2026, 12, 16)))
        self.assertEqual(
            built[0],
            ("foreign", "airlines_foreign.csv", date(2026, 12, 16), 1,
             "PLM", "WAMOS AIR S.A.", "ESTRANGEIRA REGULAR", "ATIVA"),
        )
        self.assertNotIn("a@b.com", built[0])


if __name__ == "__main__":
    unittest.main()
