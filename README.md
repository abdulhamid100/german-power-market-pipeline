# German power market pipeline

[![CI](https://github.com/abdulhamid100/german-power-market-pipeline/actions/workflows/ci.yml/badge.svg)](https://github.com/abdulhamid100/german-power-market-pipeline/actions/workflows/ci.yml)

A small data pipeline for **68,611 hours of German electricity data** (January 2019 to October 2026): prices, demand, wind and solar. Python loads the data into **DuckDB**, **dbt** turns it into a tested star schema, and GitHub Actions rebuilds everything on each push.

**Question:** how much less does solar power earn than wind, and when do prices turn negative?

## What the data shows

**1. Solar power now earns about half of the average price.** In 2019 a MWh of solar earned 93% of the average price. In 2025 it was 52%. Wind earned 87% in 2019 and 88% in 2025.

![Capture rates of wind and solar](docs/capture_rates.svg)

*2026 covers January to 29 October. It leaves out most of the dark months, so it is not directly comparable with full years.*

**2. Negative prices are mostly a midday problem.** Prices were below zero for 573 hours in 2025, up from 211 in 2019. Since January 2024, 86% of these hours fall between 10:00 and 17:00.

![Negative hours by time of day](docs/negative_hours_by_time.svg)

**3. Weekends are hit hardest.** Since January 2024, 12.6% of weekend hours had a negative price, against 3.4% on weekdays. Demand is lower on weekends while solar output stays the same.

**4. A quarter of solar power is sold below zero.** In 2025, 24% of all solar energy was produced in hours with a negative price. In 2019 it was 3%.

All numbers are written to [`docs/findings.json`](docs/findings.json) by the pipeline. CI fails if that file and the data no longer match.

## How it works

```mermaid
flowchart LR
    A[SMARD.de data] -->|extract.py| B[Parquet]
    B -->|load.py, upsert| C[(DuckDB raw)]
    C -->|dbt| D[staging]
    D -->|dbt| E[marts]
    E -->|report.py| F[charts, findings.json]
```

| Layer | Table | One row is |
|---|---|---|
| raw | `smard_hourly` | an hour, as delivered |
| staging | `stg_smard_hourly` | an hour, with German local time added |
| marts | `fct_power_hourly`, `dim_date` | an hour / a day (star schema) |
| marts | `mart_daily_market` | a day: average, spread, negative hours |
| marts | `mart_capture_prices` | a year: what wind and solar earned |
| marts | `mart_negative_price_periods` | a run of negative hours in a row |

## Decisions worth explaining

- **UTC is the key, not local time.** Every October one local hour happens twice. With local time as the key, that hour would be lost or counted double.
- **The load is an upsert.** SMARD corrects past values. Loading a file twice changes nothing, and a newer file updates the corrected hours.
- **Duplicate hours stop the load.** `ON CONFLICT` would quietly keep one of two different values, so the loader checks first.
- **Negative periods use the "gaps and islands" pattern.** `hour - row_number()` is the same for all hours of one run, so a `GROUP BY` finds each run. The longest lasted 36 hours, over Christmas 2023.

## Tests

| Kind | Examples |
|---|---|
| dbt generic tests | unique and not-null keys, foreign keys, values inside a plausible range |
| dbt business rules | no missing hour, days have 23, 24 or 25 hours (clock change), three marts agree on the number of negative hours |
| pandas cross-check | capture prices and the longest negative period, computed again without SQL |
| unit tests | parser, upsert, duplicate check |

## Run it

```bash
make install   # Python 3.12
make all       # download, load, dbt build, tests, report (about a minute)
```

`python -m pipeline.extract --live 14` adds the last 14 days from the SMARD API. A weekly [workflow](.github/workflows/live-data.yml) runs all dbt tests on that live data. A gap is only a warning there, because SMARD sometimes publishes late: on 22 December 2026 all prices of 19 December were still missing.

## Limits

- The price is the day-ahead price. What a plant really earns also depends on contracts and subsidies.
- Generation comes from SMARD's hourly values, which the grid operators can still correct later.
- Solar output is what reached the grid. Power used directly on a roof is not included.

## Data

Source: **Bundesnetzagentur | SMARD.de**, licence [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). For repeatable results the pipeline reads a frozen copy of the hourly download, published in [Tjard-Kleine/day-ahead-price-forecast](https://github.com/Tjard-Kleine/day-ahead-price-forecast), pinned to one commit and checked by checksum. This repository uses only the data from there, no code.

---

Md Abdul Hamid · [LinkedIn](https://www.linkedin.com/in/abdul--hamid) · Related project: [battery-dispatch-api](https://github.com/abdulhamid100/battery-dispatch-api)
Built with the help of an AI coding assistant (Claude). Every number above is reproduced by `make all`.
