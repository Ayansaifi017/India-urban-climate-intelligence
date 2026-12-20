# Project Architecture — India Urban Climate & Air Quality Intelligence

## End-to-End Pipeline

```mermaid
flowchart LR
    API["Open-Meteo ERA5 API\n(Hourly Reanalysis)"] --> PY["Python ETL & Feature Eng.\n(python/)"]
    PY --> CSV["Processed CSV Datasets\n(data/processed/)"]
    CSV --> SQL["SQLite Database & Queries\n(sql/)"]
    CSV --> XL["Excel Analysis Workbook\n(excel/)"]
    CSV --> PBI["Power BI PBIP\n(Star Schema + DAX + 3 Pages)"]
    SQL --> DOC["Validated Benchmarks\n(sql/results/)"]
    PBI --> INS["Editorial Climate Atlas\nInsights & Reports"]
    DOC --> INS
```

## Layer Responsibilities

| Layer | Location | Role |
| --- | --- | --- |
| **1. Data Source** | Open-Meteo ERA5 API | Supplies hourly historical weather reanalysis (`~25–28 km` grid) for Delhi, Mumbai, Kolkata, and Bengaluru (Jan 2024 – Dec 2025). |
| **2. Python Ingestion & Transformation** | `python/` | Extracts, validates, cleans, and engineers seasonal, daily, wind-direction, and extreme-event candidate datasets. |
| **3. Processed Data Layer** | `data/processed/` | Canonical CSV outputs powering downstream SQL, Excel, and Power BI layers without re-querying the API. |
| **4. SQL Analytics Layer** | `sql/` | Loads processed datasets into SQLite; executes 8 structured SQL scripts (`01_basic_queries.sql` – `08_window_functions.sql`) and exports benchmark CSVs to `sql/results/`. |
| **5. Excel Analysis Layer** | `excel/` | Provides spreadsheet-based summary checks and exploratory tables documented in `reports/excel_analysis_report.md`. |
| **6. Power BI Semantic Model & Report** | `powerbi/` | Star schema (`Dim_City`, `Dim_Date`, `Fact_DailyWeather`, `Fact_ExtremeEvents`, `Fact_WindDistribution`, `_Measures` with 16 DAX measures) and 3-page **Premium Editorial Climate Atlas** report (`.pbip`). |
| **7. Documentation & Reporting** | `docs/`, `reports/` | Data dictionary, methodology, visual identity spec, analytical findings, and portfolio summary. |

## Power BI Star Schema Notes
- `Dim_City[city]` filters `Fact_DailyWeather`, `Fact_ExtremeEvents`, and `Fact_WindDistribution`.
- `Dim_Date[Date]` filters `Fact_DailyWeather` and `Fact_ExtremeEvents`.
- `Fact_WindDistribution` is intentionally a **full-period aggregate (2024–2025)** with **no `Dim_Date` relationship**, so `Year` and `Season` slicers do not affect wind direction percentages.
