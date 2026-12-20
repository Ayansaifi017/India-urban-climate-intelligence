# Portfolio Presentation — India Urban Climate & Air Quality Intelligence

## 1. Concise Project Summary (~100 words)
India Urban Climate & Air Quality Intelligence is an end-to-end weather analytics project comparing **Delhi, Mumbai, Kolkata, and Bengaluru** across **70,176 hourly ERA5 reanalysis observations (2024–2025)**. Built with **Python, SQLite, Excel, and Power BI (PBIP + DAX)**, the project delivers a reproducible pipeline from API extraction to a three-page **Editorial Climate Atlas** dashboard. It quantifies seasonal temperature swings, monsoon rainfall concentration (`89.7%` in Mumbai vs. `52.8%` in Bengaluru), extreme hourly heat candidates (`428` hours `≥ 40 °C` in Delhi vs. `0` in Mumbai and Bengaluru), prevailing wind regimes, and 2024 vs. 2025 year-over-year variability—while maintaining strict analytical caveats against over-interpreting two years of data.

---

## 2. Resume Project Entry
**India Urban Climate Analytics Pipeline (Python, SQL, Excel, Power BI)** | *2024–2025 ERA5 Reanalysis*
- Engineered an end-to-end analytics pipeline ingesting and validating **70,176 hourly weather observations** across Delhi, Mumbai, Kolkata, and Bengaluru from the Open-Meteo ERA5 API.
- Built a relational **SQLite** database and 8 progressive SQL scripts (CTEs, joins, window functions) to produce reproducible benchmarks for temperature, monsoon rainfall, wind regimes, and YoY changes.
- Designed a **Power BI star-schema semantic model** (`6` tables, `16` DAX measures including `RANKX` and `SAMEPERIODLASTYEAR`) and a 3-page editorial dashboard (`1920 × 1080`) with structural QA reconciliation against SQL outputs.
- Surfaced key urban differences: Mumbai received **4,333.8 mm** of rain (**2.49×** Delhi's **1,737.9 mm**), while Delhi logged **428** hourly heat events `≥ 40 °C` versus `0` in Mumbai and Bengaluru.

---

## 3. LinkedIn Project Description
I built an end-to-end weather analytics project—**India Urban Climate & Air Quality Intelligence**—comparing four major Indian cities (**Delhi, Mumbai, Kolkata, Bengaluru**) using **70,176 hourly ERA5 reanalysis observations (Jan 2024 – Dec 2025)**.

**Tech Stack:** Python · SQL (SQLite) · Excel · Power BI (PBIP, Star Schema, DAX)

**Highlights:**
- **Extreme heat vs. average heat:** Mumbai had the highest mean temperature (`27.32 °C`), yet Delhi experienced the widest range (`4.7 °C – 46.5 °C`) and `428` hours `≥ 40 °C`.
- **Monsoon concentration:** `89.7%` of Mumbai's rainfall and `86.3%` of Delhi's fell during Monsoon, compared with `52.8%` in Bengaluru.
- **Engineering discipline:** Every Power BI KPI and YoY metric was reconciled against validated SQL benchmark CSVs, and two-year comparisons are explicitly framed as short-term variability rather than long-term climate trends.

*(Note: This phase covers meteorological reanalysis only; AQI integration is scoped as future work.)*

---

## 4. Five Technical Skills Demonstrated
1. **Python ETL & Data Validation** — API ingestion, cleaning, feature engineering, and automated QA scripts.
2. **SQL Analytics (SQLite)** — Schema design, aggregations, CTEs, joins, subqueries, and window functions.
3. **Data Modeling (Star Schema)** — Separating conformed dimensions (`Dim_City`, `Dim_Date`) from multi-grain fact tables (`Fact_DailyWeather`, `Fact_ExtremeEvents`, `Fact_WindDistribution`).
4. **DAX & Power BI (PBIP)** — Time-intelligence (`SAMEPERIODLASTYEAR`), dynamic ranking (`RANKX`), and version-controlled PBIR report definitions.
5. **Analytical Communication & Restraint** — Editorial visual design, clear caveats, and distinguishing statistical candidates from confirmed severe weather events.

---

## 5. Three Interview Talking Points
1. **Why grain matters:** `Fact_DailyWeather` is daily, `Fact_ExtremeEvents` is hourly candidates, and `Fact_WindDistribution` is a full-period aggregate with no `Dim_Date` relationship—keeping those grains separate prevented double-counting and misleading slicer behavior.
2. **Cross-layer reconciliation:** Instead of trusting a single dashboard visual, every headline KPI and YoY delta in Power BI was reconciled against reproducible SQL benchmark CSVs in `sql/results/`.
3. **Avoiding false claims:** With only two years of data (including leap year 2024), I explicitly avoided calling the lower 2025 temperatures a "cooling trend" and framed extreme-event records as rule-based/IQR candidates.

---

## 6. Five Likely Interview Questions & Suggested Answers

1. **Why did you use Open-Meteo ERA5 reanalysis instead of station data?**
   > ERA5 provides consistent, gap-free hourly coverage across all four cities for the same time window, which avoids missing-station bias. The trade-off is its `~25–28 km` grid resolution, which smooths hyper-local extremes—I documented that limitation explicitly.
2. **Why is `Fact_WindDistribution` not connected to `Dim_Date`?**
   > It is intentionally pre-aggregated across the full 2024–2025 period by `(city, wind_direction_compass)`. Connecting it to a date table would be artificial, so I kept it disconnected and explicitly noted in the dashboard subtitle that `Year` and `Season` slicers do not apply.
3. **How did you ensure the Page 2 YoY comparison didn't duplicate rows or show blank 2024 deltas?**
   > I configured the YoY `tableEx` with a visual-level filter `Dim_Date[Year] = 2025` so `SAMEPERIODLASTYEAR` measures cleanly return 2024 alongside current 2025 values—one row per city, zero duplicate measures.
4. **How do you distinguish an extreme-weather candidate from a real disaster?**
   > In this project, `Fact_ExtremeEvents` contains hourly records flagged by statistical (IQR) or rule-based thresholds. They are *candidates* for inspection, not official warnings or confirmed severe weather events.
5. **What would you build next if you had another sprint?**
   > Integrate station-level AQI/PM2.5 data to analyze air-quality interactions, extend the historical weather window beyond two years to study multi-year variability, and add synced slicers across all three Power BI pages.
