"""Where the ANAC open data files live, and how to build their URLs.

The VRA files follow a naming scheme with a trap: the month folder has a leading
zero and the Portuguese month name ("03 - Março"), but the file name uses the
month number without a leading zero ("VRA_20243.csv" for March 2024, but
"VRA_202411.csv" for November 2024). Everything that builds a VRA path goes
through vra_csv_url() so the trap is handled in one place.
"""

from urllib.parse import quote

BASE_URL = "https://sistemas.anac.gov.br/dadosabertos"

MONTH_NAMES_PT = [
    "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
    "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro",
]


def _join(*segments: str) -> str:
    """Build a URL under BASE_URL, percent-encoding every path segment."""
    return BASE_URL + "/" + "/".join(quote(segment) for segment in segments)


def vra_csv_url(year: int, month: int) -> str:
    """URL of the VRA (Voo Regular Ativo) CSV for one month."""
    if not 1 <= month <= 12:
        raise ValueError(f"month must be between 1 and 12, got {month}")
    folder = f"{month:02d} - {MONTH_NAMES_PT[month - 1]}"
    filename = f"VRA_{year}{month}.csv"  # no leading zero on the month
    return _join("Voos e operações aéreas", "Voo Regular Ativo (VRA)", str(year), folder, filename)


def aerodromes_csv_url() -> str:
    """URL of the public aerodrome registry CSV (always the latest version)."""
    return _join(
        "Aerodromos",
        "Aeródromos Públicos",
        "Lista de aeródromos públicos",
        "AerodromosPublicos.csv",
    )


AIRLINE_LISTS = {
    "national": ("Empresas Aereas Nacionais", "pda_empresas_aereas_nacionais.csv"),
    "foreign": ("Empresas Aereas Estrangeiras", "pda_empresas_aereas_estrangeiros.csv"),
}


def airlines_csv_url(kind: str) -> str:
    """URL of one ANAC airline list ("national" or "foreign"), always the latest version."""
    if kind not in AIRLINE_LISTS:
        raise ValueError(f"kind must be one of {sorted(AIRLINE_LISTS)}, got {kind!r}")
    folder, filename = AIRLINE_LISTS[kind]
    return _join("Operador Aéreo", folder, filename)
