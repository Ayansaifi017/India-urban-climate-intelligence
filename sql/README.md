# SQL Learning & Analytics Guide (SQLite)

This folder implements the SQL phase of **India Urban Climate & Air Quality Intelligence** using **SQLite** (free, local, zero-server database built into Python).

- **Database file**: `data/india_urban_intelligence.db`
- **Source data**: `data/processed/analytics/*.csv` (read-only; never modified)
- **Schema file**: [schema.sql](schema.sql)
- **Build & QA script**: [setup_database.py](setup_database.py)
- **Query runner**: [run_queries.py](run_queries.py)
- **Verified outputs**: `sql/results/*.csv` (`27` executed queries)

---

## 1. Database Schema & Table Relationships

`city_comparison` acts as the parent dimension table (`1` row per city). All other 6 tables link back to it via `city` (`FOREIGN KEY (city) REFERENCES city_comparison(city)`).

| Table | Rows | Primary Key | Relationship & Purpose |
| --- | ---: | --- | --- |
| `city_comparison` | 4 | `(city)` | Overall 2024–2025 city profile & ranks |
| `hourly_weather` | 70,176 | `(city, time)` | Enriched hourly observations (`17,544`/city) |
| `daily_weather` | 2,924 | `(city, date)` | Daily city totals & averages (`731` days/city) |
| `monthly_weather` | 96 | `(city, year_month)` | Monthly city totals & averages (`24` months/city) |
| `seasonal_weather` | 16 | `(city, season)` | 4 Indian meteorological seasons × 4 cities |
| `extreme_weather_events` | 2,876 | `(city, time, event_type)` | Extreme & rapid-shift weather candidates |
| `wind_direction_distribution` | 34 | `(city, wind_direction_compass)` | Wind compass frequency (`pct_of_non_calm_hours` is `NULL` for `Calm`) |

---

## 2. Progressive SQL Learning Path

Start at `01` and work upward. Each script builds on the previous one.

1. **[01_basic_queries.sql](01_basic_queries.sql)** — `SELECT`, `DISTINCT`, `LIMIT`
   - *What it does*: Chooses columns, removes duplicate values, and previews a few rows.
   - *Expected output*: `4` unique cities, `4` ordered seasons, and a `5`-row hourly preview.
2. **[02_filtering_sorting.sql](02_filtering_sorting.sql)** — `WHERE`, `AND`, `ORDER BY`
   - *What it does*: Filters rows by conditions and sorts results (`ASC` or `DESC`).
   - *Expected output*: Mumbai ranks #1 in mean temperature (`27.32°C`) and total rainfall (`4,333.8 mm`); `2` calm-wind hours appear (`Delhi`, `Mumbai`).
3. **[03_aggregations.sql](03_aggregations.sql)** — `COUNT`, `SUM`, `AVG`, `MIN`, `MAX`
   - *What it does*: Collapses many rows into single summary numbers.
   - *Expected output*: `70,176` hourly rows, `17,068` rainy hours, and `428` hot hours (`>= 40°C`) in Delhi.
4. **[04_grouping.sql](04_grouping.sql)** — `GROUP BY` and `HAVING`
   - *What it does*: Groups rows into buckets (like `city` or `year_month`), then filters grouped totals with `HAVING`.
   - *Syntax vs. interpretation*: `WHERE` filters *before* grouping; `HAVING` filters *after* grouping.
5. **[05_joins.sql](05_joins.sql)** — `INNER JOIN` and `LEFT JOIN`
   - *What it does*: Combines two tables using a shared key (`city`).
   - *Expected output*: `LEFT JOIN` keeps all `4` cities even though Bengaluru and Kolkata have no `Calm` wind rows (handled cleanly with `COALESCE(..., 0)`).
6. **[06_subqueries.sql](06_subqueries.sql)** — Scalar, `IN`, and correlated subqueries
   - *What it does*: Uses the result of one query inside another to compare against averages or find each city's peak month.
   - *Expected output*: Only Kolkata (`80.12%`) and Mumbai (`75.07%`) exceed the 4-city mean humidity (`73.94%`).
7. **[07_ctes.sql](07_ctes.sql)** — `WITH` Common Table Expressions (CTEs)
   - *What it does*: Splits multi-step calculations into named, readable temporary tables.
   - *Expected output*: Year-over-year 2024 vs. 2025 temperature and rainfall changes per city, plus prevailing non-calm wind directions.
8. **[08_window_functions.sql](08_window_functions.sql)** — `RANK()`, `LAG()`, running `SUM() OVER`
   - *What it does*: Computes ranks, previous-row comparisons, and cumulative totals **without collapsing rows**.
   - *Expected output*: Top 3 wettest months per city, Delhi's month-over-month temperature swings, and Mumbai's cumulative 2024 rainfall curve.

---

## 3. Verified Answers to Key Analytical Questions

| Question | Verified Result (2024–2025) | Result CSV |
| --- | --- | --- |
| Highest average temperature | **Mumbai** (`27.32°C`), followed by Kolkata (`26.69°C`) | `results/02_highest_avg_temp_city.csv` |
| Most total rainfall | **Mumbai** (`4,333.8 mm`, `2,166.9 mm/yr`) | `results/02_most_rainfall_city.csv` |
| Wettest month in each city | Mumbai `2024-07` (`886.3 mm`), Kolkata `2025-07` (`527.6 mm`), Delhi `2024-09` (`323.6 mm`), Bengaluru `2024-07` (`264.2 mm`) | `results/06_wettest_month_per_city.csv` |
| Seasonal rainfall differences | Monsoon dominates Mumbai (`3,887.0 mm`), Kolkata (`2,785.7 mm`), Delhi (`1,499.7 mm`), Bengaluru (`1,187.5 mm`) | `results/04_seasonal_rainfall_by_city.csv` |
| Temp change (2024 → 2025) | All 4 cities were slightly cooler in 2025: Bengaluru `-1.23°C`, Kolkata `-0.43°C`, Delhi `-0.39°C`, Mumbai `-0.30°C` | `results/07_temp_change_2024_vs_2025.csv` |
| Most hot hours (`>= 40°C`) | **Delhi** (`428` hrs), Kolkata (`16` hrs), Mumbai (`0`), Bengaluru (`0`) | `results/04_city_summary_from_hourly.csv` |
| Prevailing wind directions | Bengaluru **`W`** (`32.6%`), Delhi **`NW`** (`31.82%`), Kolkata **`S`** (`26.78%`), Mumbai **`SW`** (`24.35%`) | `results/07_prevailing_wind_by_city.csv` |
| Humidity comparison | Kolkata highest (`80.12%`), Mumbai (`75.07%`), Bengaluru (`72.06%`), Delhi lowest (`68.49%`) | `results/06_cities_above_avg_humidity.csv` |

> **Syntax vs. Analytical Interpretation**: A query can run with zero SQL errors (*syntax correctness*) and still mislead you if misused — for example, averaging hourly `precipitation` instead of summing it, or reading `wind_direction_10m = 270°` during a `0 km/h` calm hour as a westerly wind. Two years of data (`2024–2025`) also cannot prove long-term climate warming or cooling trends.

---

## 4. How to Run Locally

From the project root (`C:\projects\india-urban-intelligence`):

```powershell
# 1. Rebuild and QA-validate the SQLite database
.\.venv\Scripts\python.exe sql\setup_database.py

# 2. Execute all 8 SQL lesson scripts and save verified CSVs to sql\results\
.\.venv\Scripts\python.exe sql\run_queries.py
```
