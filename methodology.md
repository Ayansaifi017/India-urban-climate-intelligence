# Methodology — India Urban Climate & Air Quality Intelligence

## 1. Data Source & Coverage
- **Source:** Open-Meteo Historical Weather API (ERA5 reanalysis, `~25–28 km` horizontal grid resolution).
- **Period:** January 1, 2024 – December 31, 2025 (`731` calendar days; `2024` is a leap year with `366` days, `2025` has `365` days).
- **Volume:** `17,544` hourly rows per city × `4` cities = **`70,176` hourly observations**.
- **Cities Covered:** Delhi, Mumbai, Kolkata, and Bengaluru (metadata including returned grid latitude, longitude, and elevation stored in `Dim_City`).
- **Scope Boundary:** This phase analyses **meteorological variables only**. Air quality (AQI / pollutant) data is **not** included.

## 2. Extraction, Cleaning & Validation
- Data extraction and processing scripts reside in `python/`.
- Processed analytical tables are written to `data/processed/` and loaded consistently into SQLite (`sql/`), Excel (`excel/`), and Power BI (`powerbi/`).
- Validation checks confirm complete hourly continuity (`17,544` hours/city), no duplicate timestamps per city, valid units, and reconciliation across Python, SQL, and Power BI outputs.

## 3. Feature Engineering & Definitions
- **Meteorological Seasons (India, sorted by `Season Order`):**
  1. `Winter` (Dec–Feb) — `181` days in 2024–2025
  2. `Pre-monsoon` (Mar–May) — `184` days
  3. `Monsoon` (Jun–Sep) — `244` days
  4. `Post-monsoon` (Oct–Nov) — `122` days
- **Rainy Day:** A daily record where `total_precipitation_mm > 0`.
- **Temperature Anomaly (`temp_anomaly_c`):** Deviation from the city's reference baseline stored on hourly extreme-event candidate records.
- **Extreme-Weather Candidates (`Fact_ExtremeEvents`):** Hourly observations flagged by statistical (IQR) or rule-based thresholds. These are **candidates for investigation**, not confirmed severe weather events or official warnings. IQR outliers are not automatically data errors.
- **Wind Direction Distribution (`Fact_WindDistribution`):** Full-period (`2024–2025`) aggregate of hours per `(city, wind_direction_compass)` sorted by `compass_order`. `pct_of_non_calm_hours` intentionally excludes `'Calm'` hours.

## 4. SQL Analytics Layer
- SQLite schema defined in `sql/schema.sql` and loaded via `sql/setup_database.py`.
- Eight progressive query scripts (`01_basic_queries.sql` through `08_window_functions.sql`) produce reproducible benchmark CSVs stored in `sql/results/`.

## 5. Excel Analysis Layer
- Exploratory spreadsheet checks and summaries stored in `excel/` and documented in `reports/excel_analysis_report.md`.

## 6. Power BI Semantic Model & DAX
- **Tables:** `Dim_City` (`4` rows), `Dim_Date` (`731` rows, marked as Date table), `Fact_DailyWeather`, `Fact_ExtremeEvents`, `Fact_WindDistribution` (`34` rows), and `_Measures` (`16` DAX measures).
- **Key DAX Patterns:**
  - `Rainy Days` uses `CALCULATE ( COUNTROWS ( Fact_DailyWeather ), Fact_DailyWeather[total_precipitation_mm] > 0 )`.
  - `City Rank - Avg Temperature` and `City Rank - Total Rainfall` use `RANKX` with `ALLSELECTED ( Dim_City[city] )`.
  - YoY measures (`Prev Year Avg Temp (°C)`, `YoY Temp Change (°C)`, `Prev Year Precipitation (mm)`, `YoY Rain Change (mm)`, `YoY Rain Change (%)`) use `SAMEPERIODLASTYEAR ( Dim_Date[Date] )`.
- **Report Design:** 3-page `1920 × 1080` **Premium Editorial Climate Atlas** (`.pbip`) defined in `docs/EDITORIAL_CLIMATE_ATLAS_SPEC.md`.

## 7. Known Limitations
- **Two-year window (2024–2025):** Reflects short-term weather variability, not long-term climate trends (WMO climate normals require 30-year baselines).
- **Reanalysis grid (~25–28 km):** Smooths hyper-local urban heat island and station-level extremes.
- **Full-period wind aggregate:** `Fact_WindDistribution` has no `Dim_Date` relationship; `Year` and `Season` slicers do not filter wind direction percentages.
- **No AQI data:** Air quality analysis is planned as a potential future extension.
