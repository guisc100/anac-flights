# Exploration notes: ANAC VRA and aerodrome registry

Findings from task 9 of the January plan. Profiled with `ingestion/profile_sources.py` on the November 2024 file (79,949 rows) and the registry published on 2026-12-15. Header and format were also checked on the January 2023, December 2023, March 2024, October 2024, December 2024, June 2025 and October 2026 files.

Run it again with:

```
docker compose run --rm ingestion python profile_sources.py --month 2024-11
```

## VRA files

| Check | Finding |
| --- | --- |
| Location | `.../Voo Regular Ativo (VRA)/<year>/<MM - Month name>/VRA_<year><month>.csv`. Folder has a leading zero and a Portuguese name, file name has no leading zero (`VRA_20231.csv`, `VRA_202411.csv`). |
| Republication | ANAC rewrites the files (the November 2024 file shows an "updated" date of 2026-11-28). A reload of a month can bring changed rows, so the monthly load replaces the whole month. |
| Format | UTF-8 with BOM, CRLF line endings, `;` delimiter, every value quoted. |
| Banner line | Line 1 is `Atualizado em: YYYY-MM-DD`, the header is line 2. |
| Columns | 12, identical in every month checked: ICAO airline, flight number, DI code, line type code, origin ICAO, destination ICAO, scheduled departure, actual departure, scheduled arrival, actual arrival, flight status, justification code. |
| Missing values | The text `null` in time columns, never an empty string. |
| Airline name | **Not in the file.** ANAC's metadata page lists an airline name column, but the CSV only has the 3-letter ICAO code (82 airlines in November 2024). |
| Justification | Always `N/A` (the field is no longer required since April 2020, per ANAC's metadata). It carries no information. |
| Status | Only `REALIZADO` (76,492) and `CANCELADO` (3,457). |
| Line type | `N` 64,703, `I` 11,790, `G` 1,888, `C` 1,568. From the sample rows, `N` and `I` look like domestic and international passenger flights, `C` and `G` like domestic and international cargo flights. To be confirmed against ANAC's definition. |
| DI code | `0` for 77,234 rows, then `1` to `9`, `D`, `E`. ANAC describes it as the identifier digit of the leg. Most rows with a non-zero code have no scheduled time (unplanned legs). Meaning of each value still to be confirmed. |
| Time zone | **Brasília time** for every time column, per ANAC's metadata. Confirmed by the data: São Paulo to Manaus and Manaus to São Paulo both take about 4 hours, which would not hold with local times in two zones. Hourly traffic is lowest around midnight, as expected for Brasília time. |
| Fractional seconds | 1,498 scheduled times (about 2%) in November 2024 have nine decimal digits (`17:35:00.100000000`); actual times do not. They must be parsed by cutting at the seconds. |
| Codes using -1, -2 or -3 | None, so the unknown-member convention (-1 not informed, -2 not applicable, -3 not found) does not collide with real values. |

### Scope of the file and unplanned legs

ANAC says the VRA holds legs planned for the month or, for unplanned legs, legs that actually took off in that month. In November 2024, **2,092 legs (2.6%) have no scheduled time**. They are all `REALIZADO`, and most have a non-zero DI code. Cancelled legs always have a scheduled time and no actual time.

Month boundary: 21 scheduled departures are dated December 1, and actual departures range from October 31 to December 2. The reference month therefore comes from the file, not from the flight date. Whether the same leg shows up in two adjacent files still has to be checked when more than one month is loaded.

### Flight key

| Candidate key | Duplicate rows |
| --- | --- |
| airline + number + origin + scheduled departure | 6 |
| + destination | 5 |
| + actual departure | 0 |
| all 12 columns | 0 |

The 5 duplicates are data errors: the same scheduled time is repeated for flights that actually left on consecutive days. No natural key is unique.

### Extreme delays

Delay is actual minus scheduled time. For departures, 70 legs are off by more than 24 hours and 200 by more than 10 hours (maximum 4,453 minutes, about 74 hours). **Extreme values go in both directions**: the earliest is 1,460 minutes ahead of schedule. They look like recording errors (a wrong date), so the rule has to use the absolute value.

### Other

- 157 legs have the same origin and destination.
- 1,777 flight numbers are not numeric (for example `Z1929`), so the flight number is text.
- 120 of the 271 airports in the file are missing from the aerodrome registry (see below).

## Aerodrome registry

| Check | Finding |
| --- | --- |
| Location | `.../Aerodromos/Aeródromos Públicos/Lista de aeródromos públicos/AerodromosPublicos.csv` (one file, overwritten by ANAC). |
| Format | **Latin-1**, no BOM, `;` delimiter, CRLF, banner line `Atualizado em:` first. Different from the VRA files. |
| Size | 496 rows, 18 columns, the ICAO code is unique and never empty. |
| State | Full state names (`São Paulo`), 27 values, **not** 2-letter codes. The dashboard's state filter needs a 27-row seed to map names to codes. |
| Coordinates | `LATGEOPOINT` and `LONGEOPOINT` are decimal degrees with a dot, ready for a map. The `Latitude` and `Longitude` columns are degrees-minutes-seconds text. `Altitude` uses a decimal comma (`193,0`). |
| Status | `Cadastrado` 465, `Interditado` 31. |

### Coverage of VRA airports

The registry only lists **public aerodromes in Brazil**. Of the 271 airports in the November 2024 VRA, 120 are missing, and 13,707 of the 79,949 legs (17%) start or end at one of them. Most are foreign airports (Santiago, Buenos Aires, Miami, Lisbon, Bogotá, Madrid and others), and a few may be Brazilian aerodromes that are not public.

## Decisions

Proposed defaults, settled one at a time in `docs/adjustments-plan.md` before the staging models in task 12.

| Decision | Proposed default | Why |
| --- | --- | --- |
| Unplanned legs (no scheduled time) | Keep them in the fact table with a flag `is_planned` = N. They are left out of punctuality metrics because there is no schedule to compare with. | They are real flights, 2.6% of the file. Dropping them would understate traffic. |
| Flight key | A hash of the 12 source columns, plus a counter for identical rows, together with the reference month. | No natural key is unique, and the data errors are in ANAC's source. |
| Time zone | Store times as local Brasília time without a zone and document it. | It is how ANAC publishes them, and Brazil has no daylight saving time since 2019. |
| Extreme delays | Flag a leg when the absolute delay is over 24 hours (1,440 minutes), keep the row, and leave flagged legs out of average delays. | The design already says to flag and exclude, without deleting the row. |
| Airline names | A seed with the ICAO code and the airline name. | The CSV has no name column. |
| Flight status | `dim_flight_status` has only flown and cancelled, plus the unknown members. | The justification column is always `N/A`. |
| Punctuality rule | On time when the departure delay is 15 minutes or less, the usual airline-industry convention. ANAC's own delay categories start at 30 minutes ("Atraso 30-60"), which suggests its "Pontual" covers up to 30 minutes; to be confirmed, and both thresholds can be shown. Decided in task 12 with the source cited. | Needs a cited source. |
| Foreign airports | Open: either show them with only their ICAO code (as "not found", -3), or add a public-domain list of world airports as a second source. | 17% of the legs touch an airport outside the registry. Without a second source the map shows Brazilian airports only. |
| Line type | Keep all four types, and name them in `dim_line_type` once the definition is confirmed. | Cargo flights are real traffic, and the dashboard can filter by type. |
