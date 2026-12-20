# Power BI Stage 3 — DAX Measures & Validation Guide

Project: **India Urban Climate & Air Quality Intelligence**
Data model: [POWER_BI_DATA_MODEL.md](POWER_BI_DATA_MODEL.md) | [POWER_BI_IMPLEMENTATION_GUIDE.md](POWER_BI_IMPLEMENTATION_GUIDE.md)

> **Best Practice**: Create a dedicated empty table named **`_Measures`** (*Home → Enter data → Name: `_Measures` → Load*) to store all DAX measures in one clean place.

---

## 1. Core Concepts: Filter Context & `CALCULATE`

- **Filter Context**: The set of active filters applied to a visual *before* a measure runs — from slicers, rows/columns of a table/matrix, chart axes, or cross-filtering.
  - *Example*: In a matrix with `Dim_City[city]` on rows and `Dim_Date[Season]` on columns, the cell `(Mumbai, Monsoon)` evaluates `[Total Precipitation (mm)]` only on rows where `city = "Mumbai"` AND `Season = "Monsoon"` → **`3,887.0 mm`**.
- **`CALCULATE( <expression>, <filter1>, ... )`**: Modifies the filter context before evaluating `<expression>`. It is the most important function in DAX.
  - *Example*: `CALCULATE( [Total Precipitation (mm)], SAMEPERIODLASTYEAR( Dim_Date[Date] ) )` shifts the active date filter back exactly 1 year (so selecting `2025` calculates `2024` rainfall).
  - *Example*: `ALLSELECTED( Dim_City[city] )` inside `RANKX` lets each city compare itself against all currently selected cities rather than ranking against only itself (which would always return `1`).

---

## 2. Complete DAX Measures (Copy-Paste Ready)

All table and column names below match `powerbi/queries/*.pq` exactly.

### 2.1 Core Temperature & Humidity Measures

#### `Avg Temperature (°C)`
```dax
Avg Temperature (°C) =
AVERAGE ( Fact_DailyWeather[temp_mean_c] )
```
- **Calculates**: Arithmetic mean of daily average temperatures.
- **Why useful**: Headline thermal indicator for comparing cities and seasons.
- **Filter behavior**: Respects `city`, `Year`, `Month Name`, and `Season` filters automatically.
- **Assumption**: Because every day in `Fact_DailyWeather` has exactly `24` hourly records (`hours_count = 24`), averaging daily means equals the true hourly mean.

#### `Min Temperature (°C)`
```dax
Min Temperature (°C) =
MIN ( Fact_DailyWeather[temp_min_c] )
```
- **Calculates**: Lowest recorded temperature across the filtered period.
- **Why useful**: Captures cold extremes (e.g., Delhi winter `4.7°C`).
- **Filter behavior**: Always returns the absolute minimum within the active city/date selection.

#### `Max Temperature (°C)`
```dax
Max Temperature (°C) =
MAX ( Fact_DailyWeather[temp_max_c] )
```
- **Calculates**: Highest recorded temperature across the filtered period.
- **Why useful**: Captures peak heat extremes (e.g., Delhi pre-monsoon `46.5°C`).
- **Filter behavior**: Always returns the absolute maximum within the active city/date selection.

#### `Avg Humidity (%)`
```dax
Avg Humidity (%) =
AVERAGE ( Fact_DailyWeather[humidity_mean_pct] )
```
- **Calculates**: Mean daily relative humidity (%).
- **Why useful**: Compares coastal/tropical moisture (Kolkata, Mumbai) vs. inland dryness (Delhi).
- **Filter behavior**: Respects all `Dim_City` and `Dim_Date` filters.

---

### 2.2 Precipitation & Rainy Days Measures

#### `Total Precipitation (mm)`
```dax
Total Precipitation (mm) =
SUM ( Fact_DailyWeather[total_precipitation_mm] )
```
- **Calculates**: Total accumulated rainfall in millimeters (**SUM**, never `AVERAGE`).
- **Why useful**: Primary rainfall volume KPI across cities, months, and seasons.
- **Filter behavior**: Additive across all dimensions (`city`, `Year`, `Month Name`, `Season`).

#### `Avg Daily Precipitation (mm)`
```dax
Avg Daily Precipitation (mm) =
AVERAGE ( Fact_DailyWeather[total_precipitation_mm] )
```
- **Calculates**: Mean rainfall per calendar day (including dry days with `0 mm`).
- **Why useful**: Normalizes for differing period lengths (e.g., 2024 leap year `366` days vs. 2025 `365` days, or Monsoon `122` days/yr vs. Post-monsoon `61` days/yr).
- **Filter behavior**: Automatically adjusts denominator to the days in the active filter context.

#### `Rainy Days`
```dax
Rainy Days =
CALCULATE (
    COUNTROWS ( Fact_DailyWeather ),
    Fact_DailyWeather[total_precipitation_mm] > 0
)
```
- **Calculates**: Number of city-days with measurable rain (`> 0 mm`).
- **Why useful**: Distinguishes frequent light-rain cities (Kolkata: `430`, Bengaluru: `411`) from intense-burst cities (Mumbai: `335` rainy days, yet highest total rainfall!).
- **Filter behavior**: Counts matching city-day rows in the active filter context. *(When viewing totals across all 4 cities, this sums city-days: `1,448`.)*

---

### 2.3 Wind & Extreme Weather Measures

#### `Avg Wind Speed (km/h)`
```dax
Avg Wind Speed (km/h) =
AVERAGE ( Fact_DailyWeather[wind_speed_mean_kmh] )
```
- **Calculates**: Mean daily wind speed at 10 m (`km/h`).
- **Why useful**: Compares coastal wind regimes (Mumbai, Bengaluru) vs. calmer inland cities (Delhi, Kolkata).
- **Filter behavior**: Respects all `Dim_City` and `Dim_Date` filters.

#### `Extreme Event Candidates`
```dax
Extreme Event Candidates =
COUNTROWS ( Fact_ExtremeEvents )
```
- **Calculates**: Count of candidate extreme-weather rows in `Fact_ExtremeEvents`.
- **Why useful**: Highlights cities and seasons experiencing the most extreme heat, rain, wind, or rapid-shift hours.
- **Filter behavior**: Respects `Dim_City`, `Dim_Date`, and `Fact_ExtremeEvents[event_type]`.
- **Limitation**: Grain is `(city, time, event_type)`. One extreme hour triggering **two** rules (e.g., `Extreme Heat (Absolute)` AND `Local Heat Extreme (City P99)`) counts as **2** candidate rows.

---

### 2.4 City Ranking Measures

#### `City Rank - Avg Temperature`
```dax
City Rank - Avg Temperature =
IF (
    ISINSCOPE ( Dim_City[city] ),
    RANKX (
        ALLSELECTED ( Dim_City[city] ),
        [Avg Temperature (°C)],
        ,
        DESC,
        DENSE
    )
)
```
- **Calculates**: Rank of each city from warmest (`1`) to coolest (`4`) within the active date/season filter.
- **Why useful**: Dynamic ranking that updates cleanly when filtering by `Year`, `Month Name`, or `Season`.
- **`ISINSCOPE` guard**: Keeps the Total row blank so Power BI does not show a meaningless `1` at the bottom of a table.

#### `City Rank - Total Rainfall`
```dax
City Rank - Total Rainfall =
IF (
    ISINSCOPE ( Dim_City[city] ),
    RANKX (
        ALLSELECTED ( Dim_City[city] ),
        [Total Precipitation (mm)],
        ,
        DESC,
        DENSE
    )
)
```
- **Calculates**: Rank of each city from wettest (`1`) to driest (`4`).
- **Why useful**: Shows how rainfall leadership shifts by season (e.g., Mumbai in Monsoon vs. Bengaluru in Post-monsoon).

---

### 2.5 Year-over-Year (YoY) Comparison Measures

> **Important limitation**: Because the dataset contains only **2024 and 2025**, YoY measures return **`BLANK()`** when `2024` is selected (there is no `2023` data). These comparisons reflect **two-year variability**, not a long-term climate trend.

#### `Prev Year Avg Temp (°C)`
```dax
Prev Year Avg Temp (°C) =
CALCULATE (
    [Avg Temperature (°C)],
    SAMEPERIODLASTYEAR ( Dim_Date[Date] )
)
```

#### `YoY Temp Change (°C)`
```dax
YoY Temp Change (°C) =
VAR CurrTemp = [Avg Temperature (°C)]
VAR PrevTemp = [Prev Year Avg Temp (°C)]
RETURN
    IF (
        NOT ISBLANK ( CurrTemp ) && NOT ISBLANK ( PrevTemp ),
        CurrTemp - PrevTemp
    )
```
- **Expected behavior (`2025` selected)**: Bengaluru **`-1.23°C`**, Kolkata **`-0.43°C`**, Delhi **`-0.39°C`**, Mumbai **`-0.30°C`**.

#### `Prev Year Precipitation (mm)`
```dax
Prev Year Precipitation (mm) =
CALCULATE (
    [Total Precipitation (mm)],
    SAMEPERIODLASTYEAR ( Dim_Date[Date] )
)
```

#### `YoY Rain Change (mm)`
```dax
YoY Rain Change (mm) =
VAR CurrRain = [Total Precipitation (mm)]
VAR PrevRain = [Prev Year Precipitation (mm)]
RETURN
    IF (
        NOT ISBLANK ( CurrRain ) && NOT ISBLANK ( PrevRain ),
        CurrRain - PrevRain
    )
```

#### `YoY Rain Change (%)`
```dax
YoY Rain Change (%) =
DIVIDE ( [YoY Rain Change (mm)], [Prev Year Precipitation (mm)] )
```
- **Why `DIVIDE`**: Safely returns `BLANK()` instead of `#DIV/0!` when a prior-year month had `0 mm` rain (e.g., dry winter months in Mumbai).
- **Expected behavior (`2025` selected)**: Mumbai **`+135.8 mm` (`+6.5%`)**, Kolkata **`+98.9 mm` (`+5.3%`)**, Delhi **`-54.5 mm` (`-6.1%`)**, Bengaluru **`-184.1 mm` (`-15.1%`)**.

---

## 3. Exact Validation Benchmarks (SQLite & Excel Reconciliation)

Create a temporary Table visual in Power BI with `Dim_City[city]` and the measures below (with **no date filter** applied) and verify every number matches:

| City | Avg Temp (°C) | Min Temp (°C) | Max Temp (°C) | Avg RH (%) | Total Precip (mm) | Avg Daily Precip (mm) | Rainy Days | Avg Wind (km/h) | Extreme Events | Temp Rank | Rain Rank |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Mumbai** | 27.32 | 16.9 | 37.4 | 75.07 | 4,333.8 | 5.93 | 335 | 11.50 | 641 | 1 | 1 |
| **Kolkata** | 26.69 | 10.0 | 42.9 | 80.12 | 3,849.9 | 5.27 | 430 | 8.74 | 632 | 2 | 2 |
| **Delhi** | 24.98 | 4.7 | 46.5 | 68.49 | 1,737.9 | 2.38 | 272 | 8.87 | 1,014 | 3 | 4 |
| **Bengaluru** | 23.97 | 12.8 | 37.4 | 72.06 | 2,247.3 | 3.07 | 411 | 11.13 | 589 | 4 | 3 |
| **Overall** | **25.74** | **4.7** | **46.5** | **73.93** | **12,168.9** | **4.16** | **1,448** | **10.06** | **2,876** | — | — |

---

## 4. Exact Power BI Desktop Steps to Add These Measures

1. Open `powerbi/india_urban_weather.pbix`.
2. Create the measures container table: **Home → Enter data** → rename table to **`_Measures`** → click **Load**.
3. For each measure above: right-click **`_Measures` → New measure**, paste the exact DAX formula, and press **Enter**.
4. Set number formats in **Measure tools → Formatting**:
   - Temperatures, anomalies, YoY temp change: **Decimal number**, `1` or `2` decimals
   - Precipitation & YoY rain change (mm): **Decimal number**, `1` decimal, comma separator
   - `YoY Rain Change (%)`: **Percentage**, `1` decimal
   - `Rainy Days`, `Extreme Event Candidates`, Ranks: **Whole number**
5. Optionally hide the blank `Column1` inside `_Measures` (right-click → *Hide*) so `_Measures` shows the calculator icon as a clean measures table.
6. Drop a temporary Table visual onto a blank page with `Dim_City[city]` + your measures and compare against Section 3 above.
