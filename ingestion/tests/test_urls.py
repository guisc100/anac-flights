import unittest

from anac_urls import aerodromes_csv_url, vra_csv_url

BASE = "https://sistemas.anac.gov.br/dadosabertos"
VRA = "Voos%20e%20opera%C3%A7%C3%B5es%20a%C3%A9reas/Voo%20Regular%20Ativo%20%28VRA%29"


class VraUrlTest(unittest.TestCase):
    def test_month_without_zero_in_file_but_with_zero_in_folder(self):
        # January 2023: folder "01 - Janeiro", file VRA_20231.csv
        self.assertEqual(
            vra_csv_url(2023, 1),
            f"{BASE}/{VRA}/2023/01%20-%20Janeiro/VRA_20231.csv",
        )

    def test_two_digit_month(self):
        self.assertEqual(
            vra_csv_url(2024, 11),
            f"{BASE}/{VRA}/2024/11%20-%20Novembro/VRA_202411.csv",
        )

    def test_accented_month_name_is_encoded(self):
        self.assertIn("03%20-%20Mar%C3%A7o/VRA_20243.csv", vra_csv_url(2024, 3))

    def test_invalid_month_is_rejected(self):
        for month in (0, 13):
            with self.assertRaises(ValueError):
                vra_csv_url(2024, month)


class AerodromesUrlTest(unittest.TestCase):
    def test_url(self):
        self.assertEqual(
            aerodromes_csv_url(),
            f"{BASE}/Aerodromos/Aer%C3%B3dromos%20P%C3%BAblicos/"
            "Lista%20de%20aer%C3%B3dromos%20p%C3%BAblicos/AerodromosPublicos.csv",
        )



class AirlineUrlTest(unittest.TestCase):
    def test_airline_urls(self):
        from anac_urls import airlines_csv_url

        self.assertEqual(
            airlines_csv_url("foreign"),
            "https://sistemas.anac.gov.br/dadosabertos/Operador%20A%C3%A9reo/Empresas%20Aereas%20Estrangeiras/pda_empresas_aereas_estrangeiros.csv",
        )
        with self.assertRaises(ValueError):
            airlines_csv_url("other")


if __name__ == "__main__":
    unittest.main()
