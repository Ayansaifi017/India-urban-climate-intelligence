# Excel Analysis Report — India Urban Climate & Air Quality Intelligence

- **Workbook**: `excel/urban_weather_analysis.xlsx` (`43.2 KB`)
- **Builder script**: `python/build_excel_workbook.py`
- **Target compatibility**: Microsoft Excel 2021 (Office Home & Student 2021)
- **Sources used (read-only)**: `data/processed/analytics/weather_city_comparison_summary.csv`, `weather_monthly_city_summary.csv`, `weather_seasonal_city_summary.csv`, `wind_direction_distribution.csv`, cross-checked against `data/india_urban_intelligence.db`.

## Worksheets Created (8)
1. **Executive Summary** — KPI cards, dynamic city summary table, 2 bar charts, and key findings.
2. **City Comparison** — `tblCityComparison` (`A5:P9`, 4 rows), conditional formatting (data bars + color scale), and 2 comparison charts.
3. **Monthly Analysis** — wettest & hottest month summary, 24-month `SUMIFS` rainfall matrix, line chart, and `tblMonthlyWeather` (`A41:N137`, 96 rows).
4. **Seasonal Analysis** — seasonal rainfall contribution `%` matrix (`SUMIFS`/`IFERROR`), 100% stacked column chart, and `tblSeasonalWeather` (`A26:K42`, 16 rows).
5. **Yearly Comparison** — formula-driven 2024 vs 2025 temperature, rainfall, and humidity comparison with absolute and `%` changes and 2 column charts.
6. **Rainfall Analysis** — seasonal rainfall `SUMIFS` matrix, clustered column chart, and Excel 2021 PivotTable setup instructions.
7. **Temperature Analysis** — mean/min/max/range, hot hours (`>= 40°C`), comparison chart, and 2024–2025 anomaly baseline caveat.
8. **Data Dictionary** — worksheet lineage, Excel 2021 compatibility notes, and PivotTable instructions.

## Key Findings (2024–2025)
- **Warmest & wettest city**: Mumbai (`27.32°C` mean, `4,333.8 mm` total rainfall; `3,887.0 mm` in Monsoon).
- **Widest temperature range & heat**: Delhi (`4.7°C` to `46.5°C`; `428` hours `>= 40°C`).
- **Most humid & gusty**: Kolkata (`80.12%` mean RH, `430` rainy days, `44.5 km/h` max wind).
- **Coolest climate**: Bengaluru (`23.97°C` mean, `910 m` elevation).
- **2024 vs 2025 snapshot**: All 4 cities averaged slightly cooler in 2025 (`-0.30°C` to `-1.23°C`) — short-term variability, not a long-term climate trend.

## Validation Summary
- `8/8` expected worksheets present.
- `3` genuine Excel Tables, `10` native Excel charts, `224` formula cells.
- `0` unsupported Microsoft 365-only functions (`XLOOKUP`, `FILTER`, `UNIQUE`, `SORT`, `LET`, `LAMBDA`).
- `0` external links inside the `.xlsx` archive.
- `City Comparison` rainfall totals and mean temperatures reconcile exactly with SQLite (`max diff < 1e-6`).

## Limitations
- Desktop Excel (`EXCEL.EXE`) is installed, but headless COM automation for native PivotTables/PivotCharts cannot run inside this sandbox without `pywin32` and an interactive desktop session. No fake PivotTables were created; structured Excel Tables and step-by-step Excel 2021 PivotTable instructions are included instead.
- Hourly data (`70,176` rows) is intentionally excluded from the workbook to keep file size small (`43.2 KB`) and responsive on 8 GB RAM.
- Temperature anomaly baseline covers only `2024–2025` (not a WMO 30-year normal).

## Regenerate Locally
```powershell
.\.venv\Scripts\python.exe python\build_excel_workbook.py
```
