# India Urban Climate & Air Quality Intelligence

An end-to-end weather analytics project examining **Delhi, Mumbai, Kolkata, and Bengaluru** across **70,176 hourly ERA5 reanalysis observations (January 2024 – December 2025)** using **Python, SQLite, Excel, and Power BI**.

> **Scope note:** This completed phase analyses **historical meteorological data only**. Air quality (AQI) analysis is not included and is listed under future improvements.

---

## Problem Statement & Research Questions
Indian cities experience sharply contrasting climate regimes—from continental heatwaves to intense coastal monsoons. This project builds a reproducible analytics pipeline to answer:
1. How do **temperature, humidity, and rainfall** differ across four major Indian cities?
2. How heavily is annual rainfall concentrated in the **Monsoon** season in each city?
3. What **prevailing wind directions** and **hourly extreme-weather candidates** characterize each city?
4. How did **2025 compare with 2024** (short-term variability, not a long-term trend)?

---

## Key Findings (2024–2025)
- **Warmest vs. most extreme:** Mumbai averaged **`27.32 °C`** (range `16.9–37.4 °C`), while Delhi averaged `24.98 °C` across a much wider **`4.7–46.5 °C`** range (`428` hours `≥ 40 °C` vs. `0` in Mumbai and Bengaluru).
- **Rainfall gap:** Mumbai received **`4,333.8 mm`** (`2.49×` Delhi's `1,737.9 mm`), followed by Kolkata (`3,849.9 mm`) and Bengaluru (`2,247.3 mm`).
- **Monsoon concentration:** **`89.69%`** of Mumbai's rain and **`86.29%`** of Delhi's fell in Monsoon, compared with **`52.84%`** in Bengaluru.
- **Prevailing winds (non-calm):** Bengaluru **W** (`32.60%`), Delhi **NW** (`31.82%`), Kolkata **S** (`26.78%`), Mumbai **SW** (`24.35%`).
- **2024 vs. 2025:** All four cities were slightly cooler on average in 2025 (`−0.30 °C` to `−1.23 °C`), while rainfall rose in Mumbai (`+6.5%`) and Kolkata (`+5.3%`) and fell in Delhi (`−6.1%`) and Bengaluru (`−15.1%`).

See the full report in [reports/findings.md](reports/findings.md).

---

## Technology Stack
- **Python** — Data extraction, cleaning, validation, feature engineering, PBIR report builders
- **SQL (SQLite)** — Star-like relational schema and 8 progressive analytical scripts (`01`–`08`)
- **Excel** — Exploratory checks and summary workbook
- **Power BI (PBIP / PBIR / TMDL)** — Star schema (`6` tables, `16` DAX measures) and 3-page **Premium Editorial Climate Atlas**

---

## Data Source & Coverage
- **Source:** Open-Meteo Historical Weather API (ERA5 reanalysis, `~25–28 km` grid)
- **Period:** `2024-01-01` to `2025-12-31` (`731` days; `2024` leap year included)
- **Volume:** `70,176` hourly rows (`17,544` per city)

---

## Project Architecture & Folder Structure

Full diagram and layer details: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

```text
india-urban-intelligence/
├── data/                # Processed analytical CSV datasets
├── docs/                # Architecture, data dictionary, Power BI & visual specs
├── excel/               # Exploratory Excel workbook
├── powerbi/             # PBIP project, TMDL semantic model, DAX, PBIR 3-page report
├── python/              # ETL, validation, and feature-engineering scripts
├── reports/             # Analytical findings & portfolio description
├── sql/                 # SQLite schema, setup, 8 query scripts, benchmark CSVs
├── methodology.md       # Detailed methodology & limitations
└── README.md
```

---

## Dashboard Screenshots

### Page 1 — Executive Overview
![Executive Overview](docs/screenshots/page1_executive_overview.png)

### Page 2 — Climate & Seasonal Analysis
![Climate & Seasonal Analysis](docs/screenshots/page2_climate_seasonal.png)

### Page 3 — City Comparison & Extreme Weather
![City Comparison & Extreme Weather](docs/screenshots/page3_city_comparison_extremes.png)

---

## Reproducing the Project

1. **Python environment:** Create/activate a virtual environment and install the minimal dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
2. **Validate & build analytical datasets** *(raw ERA5 data is already included — no re-download needed)*:
   ```powershell
   .\.venv\Scripts\python.exe python\validate_data.py
   .\.venv\Scripts\python.exe python\build_analytics.py
   .\.venv\Scripts\python.exe -m unittest python\test_validate_data.py python\test_build_analytics.py -v
   ```
3. **SQLite database & SQL benchmarks** *(regenerates `data/india_urban_intelligence.db`)*:
   ```powershell
   .\.venv\Scripts\python.exe sql\setup_database.py
   .\.venv\Scripts\python.exe sql\run_queries.py
   ```
4. **Excel 2021 workbook:**
   ```powershell
   .\.venv\Scripts\python.exe python\build_excel_workbook.py
   ```
5. **Power BI (PBIP):** Open `powerbi/india_urban_weather.pbip` in Power BI Desktop (Developer Mode / PBIP). *Note: If cloned to a different directory, update the local CSV paths inside Power Query (`powerbi/queries/*.pq` or Transform Data → Data source settings) before refreshing.*

---

## Documentation Links
- [Analytical Findings](reports/findings.md)
- [Portfolio Description](reports/portfolio_description.md)
- [Methodology](methodology.md)
- [Architecture](docs/ARCHITECTURE.md)
- [Data Dictionary](docs/DATA_DICTIONARY.md)
- [Editorial Climate Atlas Spec](docs/EDITORIAL_CLIMATE_ATLAS_SPEC.md)
- [Power BI DAX Guide](docs/POWER_BI_DAX_GUIDE.md)
- [SQL README](sql/README.md)

---

## Limitations & Future Improvements
- **Two-year window (2024–2025):** Reflects short-term variability, not long-term climate trends (WMO normals require 30 years).
- **Reanalysis resolution (~25–28 km):** Smooths hyper-local station extremes.
- **No AQI data yet:** Integrating PM2.5 / AQI data and extending the multi-year weather baseline are top next steps.
