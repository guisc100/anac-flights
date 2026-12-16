# Adjustments plan: open decisions after exploration

Task 9 (`docs/exploration-notes.md`) left a short list of decisions that shape the staging models and the star schema. They are settled one at a time, in this order, and each answer is written back here with the date.

Items 1 to 3 are needed before the staging model `stg_vra_flights` (task 12). The others can wait for February without blocking January.

| # | Topic | Question | Proposed default | Needed by | Status |
| --- | --- | --- | --- | --- | --- |
| 1 | Unplanned legs | 2,092 legs (2.6%) have no scheduled time. Keep or drop? | Keep, with flag `is_planned` = N, and leave them out of punctuality metrics | Task 12 | **Decided 2026-12-15: keep** |
| 2 | Flight key | No natural key is unique (5 duplicates from source errors). What identifies a row? | Hash of the 12 source columns plus a counter for identical rows, with the reference month | Task 12 | **Decided 2026-12-15: hash of the 12 columns plus a counter** |
| 3 | Extreme delays | Delays go beyond 24 hours in both directions. What is flagged? | Flag when the absolute delay is over 1,440 minutes, keep the row, exclude flagged legs from averages | Task 12 | **Decided 2026-12-15: flag when the absolute delay is over 1,440 minutes** |
| 4 | Foreign airports | 120 of 271 VRA airports (17% of legs) are not in the registry. | Add a public-domain list of world airports as a seed | February | **Decided 2026-12-16: add a public world-airports list as a seed** |
| 5 | Airline names | The CSV has only the 3-letter ICAO code. | Seed with ICAO code and name, from public sources | February | **Decided 2026-12-16: ANAC lists of national and foreign airlines (ICAO code and legal name) as sources, plus a small seed of display names for the largest airlines; unmatched codes fall on the -3 member** |
| 6 | State names | The registry uses full names, not 2-letter codes. | 27-row seed mapping name to code | February | **Decided 2026-12-16: 27-row seed mapping state name to 2-letter code** |
| 7 | Line type and DI labels | Meaning of line types `N`, `I`, `C`, `G` and of DI codes. | Confirm against ANAC's definitions, then label them in the dimensions | February | **Decided 2026-12-16: label line types as inferred (N/I = domestic/international passenger, C/G = domestic/international cargo), clearly marked as inferred from the data in the docs; DI codes stay as raw codes until ANAC's definition is confirmed** |
| 8 | Flight status | The justification column is always `N/A`. | `dim_flight_status` has only flown and cancelled, plus the unknown members | February | **Decided 2026-12-16: only flown and cancelled plus the -1/-2/-3 members; justification column left out (always `N/A`)** |
| 9 | Punctuality rule | What counts as on time? | 15 minutes or less (usual airline convention), with the ANAC 30-minute band shown too, source cited | Task 12 / February | **Decided 2026-12-16: on time = departure delay of 15 minutes or less; ANAC's 30+ minute bands (30-60, 60-120, 120-240, over 240) also exposed as band columns** |
| 10 | Month overlap | Does a leg appear in two adjacent monthly files? | Load October and December 2024 next to November and compare | Before the historical load | **Checked 2026-12-16: no overlap. Oct, Nov and Dec 2024 share 0 identical legs (all 12 columns). Legs are assigned to exactly one monthly file, so the reference month comes from the file and no cross-month deduplication is needed** |

## How each decision is closed

1. State the question and the proposed default.
2. Record the answer and the date in the Status column.
3. Update `docs/exploration-notes.md` or the model documentation if the answer changes it.
