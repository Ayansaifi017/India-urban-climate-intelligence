# Power BI Data Model & Architecture Plan

Project: **India Urban Climate & Air Quality Intelligence**
Status: **Planning & Design Only** (no `.pbix` created, no DAX written yet)

---

## 1. Environment Inspection

- **Power BI Desktop**: **Installed**
  - Path: `C:\Program Files\Microsoft Power BI Desktop\bin\PBIDesktop.exe`
  - Version: **`2.160.1233.0` (`26.11`)**
- **Hardware context**: Ryzen 5 7520U, **8 GB RAM** — keep the data model lean and avoid redundant pre-aggregated tables.
- **Automation limitation**: Power BI Desktop `.pbix` files are binary packages with no headless Python/CLI writer supported in this environment. No fake `.pbix` will be created. The next implementation stage will provide exact Power Query steps, model setup instructions, and DAX measures for you to load directly in Power BI Desktop.

---

## 2. Source Consistency Check

All 7 analytical CSVs in `data/processed/analytics/` match `data/india_urban_intelligence.db` **100% row-for-row**, and `excel/urban_weather_analysis.xlsx` contains all 8 verified worksheets:

| Dataset (CSV / SQLite) | Size | Rows × Cols | Decision for Power BI |
| --- | ---: | ---: | --- |
| `weather_daily_city_summary.csv` | 385.3 KB | `2,924 × 25` | **IMPORT** → Primary fact table (`Fact_DailyWeather`) |
| `weather_city_comparison_summary.csv` | 1.0 KB | `4 × 29` | **IMPORT (metadata only)** → `Dim_City` (`city`, `lat`, `lon`, `elevation_m`) |
| `extreme_weather_event_candidates.csv` | 478.5 KB | `2,876 × 19` | **IMPORT (optional secondary fact)** → `Fact_ExtremeEvents` |
| `wind_direction_distribution.csv` | 1.8 KB | `34 × 10` | **IMPORT (small summary)** → `Fact_WindDistribution` (for wind-rose visual) |
| `weather_hourly_enriched.csv` | 11.2 MB | `70,176 × 28` | **DEFER / SKIP initially** (only needed for hour-of-day visuals or future hourly AQI joins) |
| `weather_monthly_city_summary.csv` | 11.8 KB | `96 × 24` | **DO NOT IMPORT** (redundant — compute dynamically from `Fact_DailyWeather` + `Dim_Date`) |
| `weather_seasonal_city_summary.csv` | 2.0 KB | `16 × 21` | **DO NOT IMPORT** (redundant — compute dynamically from `Fact_DailyWeather` + `Dim_Date`) |

> **Why skip monthly and seasonal CSVs?** In a star schema, pre-aggregated tables duplicate metrics that Power BI already computes dynamically when sliced by `Month` or `Season`. Keeping one daily fact table (`2,924` rows) prevents double-counting and keeps the model clean and fast.

---

## 3. Proposed Star Schema

```mermaid
erDiagram
    DIM_CITY ||--o{ FACT_DAILY_WEATHER : "1 : Many (Single)"
    DIM_DATE ||--o{ FACT_DAILY_WEATHER : "1 : Many (Single)"
    DIM_CITY ||--o{ FACT_EXTREME_EVENTS : "1 : Many (Single)"
    DIM_DATE ||--o{ FACT_EXTREME_EVENTS : "1 : Many (Single)"
    DIM_CITY ||--o{ FACT_WIND_DISTRIBUTION : "1 : Many (Single)"

    DIM_CITY {
        text city PK
        float grid_latitude
        float grid_longitude
        float elevation_m
    }
    DIM_DATE {
        date date PK
        int year
        int month_number
        text month_name
        text year_month
        int quarter
        int day
        text weekday_name
        bool is_weekend
        text season
        int season_order
    }
    FACT_DAILY_WEATHER {
        text city FK
        date date FK
        float temp_mean_c
        float temp_min_c
        float temp_max_c
        float humidity_mean_pct
        float total_precipitation_mm
        int rainy_hours
        float wind_speed_max_kmh
        float cloud_cover_mean_pct
        float temp_anomaly_mean_c
    }
    FACT_EXTREME_EVENTS {
        text city FK
        date date FK
        text time
        text event_type
        float observed_value
        text unit
        float city_threshold
    }
    FACT_WIND_DISTRIBUTION {
        text city FK
        text wind_direction_compass
        int compass_order
        int hours_count
        float pct_of_all_hours
        float pct_of_non_calm_hours
        float mean_wind_speed_kmh
    }
```

### Relationships Table

| From (Dimension) | To (Fact) | Key | Cardinality | Cross-Filter Direction | Active? |
| --- | --- | --- | --- | --- | --- |
| `Dim_City[city]` | `Fact_DailyWeather[city]` | `city` | `1 : *` | **Single** (`Dim` → `Fact`) | Yes |
| `Dim_Date[date]` | `Fact_DailyWeather[date]` | `date` | `1 : *` | **Single** (`Dim` → `Fact`) | Yes |
| `Dim_City[city]` | `Fact_ExtremeEvents[city]` | `city` | `1 : *` | **Single** (`Dim` → `Fact`) | Yes |
| `Dim_Date[date]` | `Fact_ExtremeEvents[date]` | `date` | `1 : *` | **Single** (`Dim` → `Fact`) | Yes |
| `Dim_City[city]` | `Fact_WindDistribution[city]` | `city` | `1 : *` | **Single** (`Dim` → `Fact`) | Yes |

*(Never join fact tables directly to each other — always slice them through shared dimensions `Dim_City` and `Dim_Date`.)*

---

## 4. Minimum Power Query Transformations

1. **Set explicit data types** on import:
   - `date`: **Date** (not Date/Time, not Text)
   - `year`, `month_number`, `quarter`, `day`, `season_order`, `compass_order`, `hours_count`, `rainy_hours`: **Whole Number**
   - Temperatures, precipitation, humidity, wind speeds, anomalies, lat/lon, elevation: **Decimal Number**
   - `is_weekend`: **True/False**
2. **Build `Dim_City`**: Keep only `city`, `grid_latitude`, `grid_longitude`, `elevation_m` from `weather_city_comparison_summary.csv` (drop pre-aggregated KPI columns so they aren't confused with dynamic measures).
3. **Build `Dim_Date`**: Create a clean 731-row calendar table (`2024-01-01` to `2025-12-31`), mark as **Date Table**, and add Indian meteorological `season` + `season_order` (`Winter=1`, `Pre-monsoon=2`, `Monsoon=3`, `Post-monsoon=4`).
4. **Remove duplicate date attributes** from `Fact_DailyWeather` (keep only `city`, `date`, and numeric measures) so users always slice by `Dim_Date`.
5. **Sort-by columns** in Model View:
   - `month_name` sorted by `month_number`
   - `season` sorted by `season_order`
   - `wind_direction_compass` sorted by `compass_order`

---

## 5. Potential Pitfalls to Avoid Before Building

1. **Date parsing locale**: Windows regional settings can misread `YYYY-MM-DD` if typed loosely. Always enforce ISO Date type in Power Query (`Date` type using `en-US` / invariant culture).
2. **Auto Date/Time bloat**: Turn off Power BI's built-in *Auto Date/Time* option once `Dim_Date` is marked as the official Date Table.
3. **Alphabetical sorting**: Without *Sort by Column*, months sort `April, August, December...` and seasons sort `Monsoon, Post-monsoon, Pre-monsoon, Winter`.
4. **Granularity mismatch**: `Fact_DailyWeather` is daily (`1` row/city/day), while `Fact_ExtremeEvents` can have **multiple rows on the same day** (hourly events triggering multiple rules). Never sum daily rainfall inside a table visual containing `Fact_ExtremeEvents`.
5. **Precipitation aggregation**: Always aggregate `total_precipitation_mm` with **SUM**, never **AVERAGE**.
6. **Calm wind NULLs**: `Fact_WindDistribution[pct_of_non_calm_hours]` is intentionally `NULL` for `Calm` rows (`Delhi`, `Mumbai`). Leave it blank/null — do **not** replace with `0` if averaging across sectors.
7. **2-year baseline caveat**: Label `temp_anomaly_mean_c` clearly in report tooltips/subtitles as a **2024–2025 baseline**, not a 30-year climatological normal.
8. **Future air-quality extension**: When CPCB/OpenAQ air-quality data is added later, attach it as a new `Fact_DailyAirQuality` table linking directly to the exact same `Dim_City` and `Dim_Date` dimensions!
