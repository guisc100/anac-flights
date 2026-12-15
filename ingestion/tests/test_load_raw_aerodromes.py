import tempfile
import unittest
from datetime import date
from pathlib import Path

from load_raw_aerodromes import EXPECTED_HEADER, build_rows, read_registry

ROW = ["SBRB", "AC0001", "Plácido de Castro", "RIO BRANCO", "Acre", "Rio Branco", "Acre",
       "-9.8683333", "-67.898056", "09°52'06\"S", "067°53'53\"W", "193,0",
       "VFR / IFR - CAT I", "VFR / IFR - CAT I", "Cadastrado", "", "", ""]


def write_file(directory: str, header: list[str], rows: list[list[str]]) -> Path:
    path = Path(directory) / "aerodromes_test.csv"
    lines = ["Atualizado em: 2026-12-15"] + [";".join(line) for line in [header] + rows]
    path.write_bytes(("\r\n".join(lines) + "\r\n").encode("latin-1"))
    return path


class ReadRegistryTest(unittest.TestCase):
    def test_reads_latin1_accents_and_banner(self):
        with tempfile.TemporaryDirectory() as directory:
            updated_on, rows = read_registry(write_file(directory, EXPECTED_HEADER, [ROW]))
        self.assertEqual(updated_on, date(2026, 12, 15))
        self.assertEqual(rows[0][2], "Plácido de Castro")
        self.assertEqual(rows[0][11], "193,0")

    def test_changed_header_is_rejected(self):
        header = EXPECTED_HEADER[:-1] + ["Outra Coluna"]
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                read_registry(write_file(directory, header, [ROW]))


class BuildRowsTest(unittest.TestCase):
    def test_control_columns_first_rows_numbered_from_one(self):
        built = list(build_rows([ROW, ROW], "aerodromes_public.csv", date(2026, 12, 15)))
        self.assertEqual(built[0][:3], ("aerodromes_public.csv", date(2026, 12, 15), 1))
        self.assertEqual(built[1][2], 2)
        self.assertEqual(list(built[0][3:]), ROW)


if __name__ == "__main__":
    unittest.main()
