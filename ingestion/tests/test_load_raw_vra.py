import tempfile
import unittest
from datetime import date
from pathlib import Path

from load_raw_vra import EXPECTED_HEADER, build_rows, read_vra_file


def write_file(directory: str, header: list[str], rows: list[list[str]], banner="Atualizado em: 2026-11-28") -> Path:
    path = Path(directory) / "vra_test.csv"
    lines = [banner] + [";".join(f'"{v}"' for v in line) for line in [header] + rows]
    path.write_bytes(("﻿" + "\r\n".join(lines) + "\r\n").encode("utf-8"))
    return path


ROW = ["GLO", "2093", "0", "N", "SBFL", "SBGL", "2024-11-21 17:35:00", "2024-11-21 17:31:00",
       "2024-11-21 19:05:00", "2024-11-21 19:10:00", "REALIZADO", "N/A"]
CANCELLED = ["AZU", "4001", "0", "N", "SBKP", "SBCT", "2024-11-22 08:00:00", "null",
             "2024-11-22 09:10:00", "null", "CANCELADO", "N/A"]


class ReadVraFileTest(unittest.TestCase):
    def test_reads_banner_and_rows_and_keeps_null_text(self):
        with tempfile.TemporaryDirectory() as directory:
            updated_on, rows = read_vra_file(write_file(directory, EXPECTED_HEADER, [ROW, CANCELLED]))
        self.assertEqual(updated_on, date(2026, 11, 28))
        self.assertEqual(rows, [ROW, CANCELLED])
        self.assertEqual(rows[1][7], "null")

    def test_changed_header_is_rejected(self):
        header = EXPECTED_HEADER[:-1] + ["Outra Coluna"]
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                read_vra_file(write_file(directory, header, [ROW]))

    def test_row_with_wrong_width_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                read_vra_file(write_file(directory, EXPECTED_HEADER, [ROW[:-1]]))


class BuildRowsTest(unittest.TestCase):
    def test_control_columns_come_first_and_rows_are_numbered_from_one(self):
        built = list(build_rows([ROW, CANCELLED], date(2024, 11, 1), "vra_2024-11.csv", date(2026, 11, 28)))
        self.assertEqual(built[0][:4], (date(2024, 11, 1), "vra_2024-11.csv", date(2026, 11, 28), 1))
        self.assertEqual(built[1][3], 2)
        self.assertEqual(list(built[0][4:]), ROW)


if __name__ == "__main__":
    unittest.main()
