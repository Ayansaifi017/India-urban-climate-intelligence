# Data Dictionary & Feature Engineering Documentation

Project: **India Urban Climate & Air Quality Intelligence**
Source master dataset: `data/processed/india_urban_weather.csv` (`70,176` hourly rows × `9` columns, `2024-01-01` to `2025-12-31`, `Asia/Kolkata`, Open-Meteo ERA5 reanalysis).

---

## 1. Source Weather Columns (Unchanged)

| Column | Type | Unit | Description |
| --- | --- | --- | --- |
| `city` | text | — | City name: `Delhi`, `Mumbai`, `Bengaluru`, `Kolkata` |
| `time` | ISO 8601 text | local (`Asia/Kolkata`) | Hour timestamp (`YYYY-MM-DDTHH:MM`) |
| `temperature_2m` | float | °C | Air temperature at 2 m above ground |
| `relative_humidity_2m` | integer | % | Relative humidity at 2 m |
| `dew_point_2m` | float | °C | Dew point temperature at 2 m |
| `precipitation` | float | mm | Hourly accumulated precipitation |
| `wind_speed_10m` | float | km/h | Wind speed at 10 m |
| `wind_direction_10m` | integer | ° | Wind direction (`0°–360°`, where `360° = 0° = North`) |
| `cloud_cover` | integer | % | Instantaneous total cloud cover |

---

## 2. Engineered Features & Documented Thresholds

### 2.1 Date & Season Features

| Column | Type | Formula / Rule |
| --- | --- | --- |
| `date` | text | `YYYY-MM-DD` extracted from `time` |
| `hour` | int | Hour of day (`0`–`23`) |
| `year` | int | Calendar year (`2024`, `2025`) |
| `year_month` | text | `YYYY-MM` |
| `month_number` | int | Calendar month (`1`–`12`) |
| `month_name` | text | Full English month name (`January`–`December`) |
| `quarter` | int | Calendar quarter (`1`–`4`) |
| `day` | int | Day of month (`1`–`31`) |
| `weekday_name` | text | Full English weekday name (`Monday`–`Sunday`) |
| `is_weekend` | bool | `True` for Saturday/Sunday (`day_of_week >= 5`), else `False` |
| `season` | text | Indian meteorological season (see below) |
| `season_order` | int | Chronological sort order: Winter=`1`, Pre-monsoon=`2`, Monsoon=`3`, Post-monsoon=`4` |

**Indian Meteorological Seasons** (IMD convention):
- **Winter**: December, January, February (`month_number` ∈ `{12, 1, 2}`)
- **Pre-monsoon**: March, April, May (`{3, 4, 5}`)
- **Monsoon**: June, July, August, September (`{6, 7, 8, 9}`)
- **Post-monsoon**: October, November (`{10, 11}`)

> **Assumption**: Seasonal summaries aggregate calendar months across 2024 and 2025 (`days_count`: Winter=181, Pre-monsoon=184, Monsoon=244, Post-monsoon=122). Note that Winter combines Jan–Feb 2024, Dec 2024, Jan–Feb 2025, and Dec 2025 rather than two contiguous DJF winters. `mean_annual_season_precip_mm = total_precipitation_mm / 2` gives a comparable per-year seasonal rainfall estimate.

---

### 2.2 Rainfall Intensity (`rainfall_intensity` & `is_rainy_hour`)

- `is_rainy_hour`: `True` if `precipitation > 0.0`, else `False`.
- Hourly precipitation intensity categories (`mm/hr`):

| Category | Rule (mm/hr) | Reasoning |
| --- | --- | --- |
| `No Rain` | `== 0.0` | Dry hour |
| `Trace / Drizzle` | `> 0.0` and `< 0.5` | Light mist, drizzle, or minimal grid-cell accumulation |
| `Light` | `>= 0.5` and `< 2.5` | Standard light hourly rainfall rate |
| `Moderate` | `>= 2.5` and `< 7.5` | Standard moderate hourly rainfall rate |
| `Heavy` | `>= 7.5` | Heavy hourly rainfall rate (adapted to hourly data; max observed ERA5 grid-cell value is `14.8 mm/hr`) |

> **Why hourly thresholds differ from IMD daily thresholds**: IMD's official rainfall classification (Light, Moderate, Heavy, Very Heavy) applies to **24-hour totals** (e.g., Heavy = 64.5–115.5 mm/day). Applying daily cutoffs directly to hourly ERA5 data would hide almost every intense rain hour. These AMS/UK Met-style hourly rate bands provide balanced, physically meaningful bins for hourly reanalysis data.

---

### 2.3 Wind Direction Compass (`wind_direction_compass` & `is_calm_wind`)

- `is_calm_wind`: `True` when `wind_speed_10m == 0.0`.
- **Calm handling**: When wind speed is `0.0 km/h`, wind bearing is physically undefined/nominal (both calm hours in this dataset carry `270°`), so `wind_direction_compass` is explicitly labeled **`Calm`** rather than assigned to `"W"`.
- **8-point compass sectors** (for `wind_speed_10m > 0`): angles are normalized with `angle = wind_direction_10m % 360` so both `0°` and `360°` map cleanly to `0°` (**N**). Each sector spans `45°` centered on its bearing:

| Sector | Bearing Range |
| --- | --- |
| `N` | `[337.5°, 360°)` ∪ `[0°, 22.5°)` (includes `360°`) |
| `NE` | `[22.5°, 67.5°)` |
| `E` | `[67.5°, 112.5°)` |
| `SE` | `[112.5°, 157.5°)` |
| `S` | `[157.5°, 202.5°)` |
| `SW` | `[202.5°, 247.5°)` |
| `W` | `[247.5°, 292.5°)` |
| `NW` | `[292.5°, 337.5°)` |

---

### 2.4 Humidity Category (`humidity_category`)

Relative humidity bands (`relative_humidity_2m`, `%`), aligned with common meteorological/thermal-comfort reporting bands:

| Category | Rule (%) | Reasoning |
| --- | --- | --- |
| `Very Dry` | `< 30` | Arid / heat-wave dryness |
| `Dry` | `>= 30` and `< 50` | Low ambient moisture |
| `Moderate` | `>= 50` and `< 70` | Mid-range humidity |
| `Humid` | `>= 70` and `< 85` | Elevated moisture / sticky conditions |
| `Very Humid` | `>= 85` | Near-saturation, heavy monsoon, or morning fog |

---

### 2.5 Temperature Anomaly (`temp_monthly_baseline_c` & `temp_anomaly_c`)

- **Baseline formula**:
  `temp_monthly_baseline_c(city, month_number) = mean(temperature_2m)` across all hourly records in both `2024` and `2025` for that `(city, month_number)`.
- **Anomaly formula**:
  `temp_anomaly_c = temperature_2m - temp_monthly_baseline_c`
- **Interpretation**: Positive values mean warmer than that city's 2024–2025 average for that calendar month; negative values mean cooler.
- **Important limitation**: A formal WMO climatological anomaly uses a **30-year baseline (e.g., 1991–2020)**. Because this dataset covers only 2 years (`2024–2025`), `temp_anomaly_c` is an **intra-dataset 2-year monthly baseline**, NOT evidence of long-term climate change or warming trends. By construction, the mean anomaly within every `(city, month_number)` group is `0.0°C`.

---

## 3. Analytical Datasets (`data/processed/analytics/`)

All precipitation totals in aggregated tables are computed as **`SUM(precipitation)`**, never `MEAN`. All CSVs use `utf-8-sig` encoding so symbols like `°C` render correctly in Excel 2021.

### 3.1 `weather_hourly_enriched.csv` (`70,176` rows × `28` columns)
- **Grain**: `(city, time)` — every original hourly record preserved.
- **Columns**: 9 source columns + 12 date/season columns + 7 weather feature columns (`is_rainy_hour`, `rainfall_intensity`, `is_calm_wind`, `wind_direction_compass`, `humidity_category`, `temp_monthly_baseline_c`, `temp_anomaly_c`).
- **Use for**: diurnal patterns (hour-of-day curves), weekday vs. weekend checks, humidity/rainfall intensity shares, and future hour-level air-quality joins.

### 3.2 `weather_daily_city_summary.csv` (`2,924` rows × `25` columns)
- **Grain**: `(city, date)` — `731` days × `4` cities (2024 leap year + 2025).
- **Columns**: `city`, `date`, date/season attributes, `hours_count`, `temp_mean_c`, `temp_min_c`, `temp_max_c`, `temp_range_c`, `humidity_mean_pct`, `dew_point_mean_c`, `total_precipitation_mm` (**SUM**), `rainy_hours`, `wind_speed_mean_kmh`, `wind_speed_max_kmh`, `cloud_cover_mean_pct`, `temp_anomaly_mean_c`.
- **Use for**: daily trend lines, Excel pivot tables, heat-wave/rain-spell tracking, and joining daily air-quality indices (e.g., CPCB PM2.5/AQI).

### 3.3 `weather_monthly_city_summary.csv` (`96` rows × `24` columns)
- **Grain**: `(city, year_month)` — `24` months × `4` cities.
- **Columns**: `city`, `year`, `year_month`, `month_number`, `month_name`, `quarter`, `season`, `season_order`, `days_count`, `hours_count`, `temp_mean_c`, `temp_min_c`, `temp_max_c`, `temp_range_c`, `humidity_mean_pct`, `dew_point_mean_c`, `total_precipitation_mm` (**SUM**), `rainy_hours`, `rainy_days`, `wind_speed_mean_kmh`, `wind_speed_max_kmh`, `cloud_cover_mean_pct`, `temp_monthly_baseline_c`, `temp_anomaly_mean_c`.
- **Use for**: year-over-year comparisons (2024 vs. 2025 by month), monsoon onset/retreat comparison, and monthly anomaly charts.

### 3.4 `weather_seasonal_city_summary.csv` (`16` rows × `21` columns)
- **Grain**: `(city, season)` — `4` seasons × `4` cities across 2024–2025.
- **Columns**: `city`, `season`, `season_order`, `days_count`, `hours_count`, `temp_mean_c`, `temp_min_c`, `temp_max_c`, `temp_range_c`, `temp_std_c`, `humidity_mean_pct`, `dew_point_mean_c`, `total_precipitation_mm` (**SUM**), `mean_annual_season_precip_mm`, `rainy_hours`, `rainy_days`, `wind_speed_mean_kmh`, `wind_speed_max_kmh`, `calm_wind_hours`, `prevailing_wind_direction` (non-calm mode), `cloud_cover_mean_pct`.
- **Use for**: direct cross-city seasonal comparison (Research Question 3).

### 3.5 `weather_city_comparison_summary.csv` (`4` rows × `29` columns)
- **Grain**: `city` — overall 2024–2025 city profile.
- **Columns**: grid metadata (`grid_latitude`, `grid_longitude`, `elevation_m`), `hours_count`, `days_count`, temperature stats (`mean`, `min`, `max`, `range`, `std`), `humidity_mean_pct`, `dew_point_mean_c`, `total_precipitation_mm`, `mean_annual_precip_mm`, `rainy_hours`, `rainy_hours_pct`, `rainy_days`, `wind_speed_mean_kmh`, `wind_speed_max_kmh`, `calm_wind_hours`, `prevailing_wind_direction`, `cloud_cover_mean_pct`, `hot_hours_ge_40c`, `heavy_rain_hours_ge_7_5mm`, and ranks (`1 = highest`) for mean temperature, total precipitation, mean humidity, and mean wind speed.
- **Use for**: executive KPI summary table and headline city comparisons (Research Question 1).

### 3.6 `extreme_weather_event_candidates.csv` (`2,876` rows × `19` columns)
- **Grain**: `(city, time, event_type)` — an observation may appear more than once if it triggers multiple rules (e.g., both `Extreme Heat (Absolute)` and `Local Heat Extreme (City P99)`).
- **Trigger rules** (all records retained in source datasets):
  - `Extreme Heat (Absolute)`: `temperature_2m >= 40.0°C`
  - `Heavy Hourly Rain (Absolute)`: `precipitation >= 7.5 mm/hr`
  - `Local Heat Extreme (City P99)`: `temperature_2m >= city 99th percentile`
  - `Local Cold Extreme (City P01)`: `temperature_2m <= city 1st percentile`
  - `High Wind Extreme (City P99)`: `wind_speed_10m >= city 99th percentile`
  - `Local Rain Extreme (City Rainy-Hr P99)`: `precipitation >= city 99th percentile of rainy hours (> 0 mm)`
  - `Rapid Temperature Shift`: `|ΔT/hr| >= 8.0°C`
  - `Rapid Humidity Shift`: `|ΔRH/hr| >= 30.0%`
  - `Rapid Wind Speed Shift`: `|Δwind/hr| >= 20.0 km/h`
- **Use for**: investigating extreme heat, storm squalls, and intense rainfall episodes (Research Question 4).

### 3.7 `wind_direction_distribution.csv` (`34` rows × `10` columns)
- **Grain**: `(city, wind_direction_compass)`. Has `34` rows rather than `36` because only Delhi and Mumbai experienced `Calm` (`wind_speed_10m == 0`) hours (1 hour each).
- **Columns**: `city`, `wind_direction_compass`, `compass_order`, `hours_count`, `pct_of_all_hours`, `pct_of_non_calm_hours` (`NaN` for `Calm` rows so non-calm percentages sum to `100.0%` per city), `mean_wind_speed_kmh`, `max_wind_speed_kmh`, `mean_temp_c`, `mean_humidity_pct`.
- **Use for**: wind-rose style comparisons and checking directional wind regimes across cities.

### 3.8 Reconciliation Reports
- `analytics_validation_report.csv` — 19 automated post-build reconciliation checks (city coverage, date/row counts, duplicate keys, missing values, IMD season accuracy, precipitation SUM reconciliation, wind sector & calm checks, anomaly formula & zero-mean verification).
- `analytics_validation_report.json` — machine-readable version of the same report.

---

## 4. Key Caveats & Modeling Assumptions
- **ERA5 spatial resolution**: Reanalysis data represents `~0.25°` (`~25–28 km`) grid cells rather than single street-level weather stations, so localized heat islands or cloudbursts are smoothed.
- **No causation claims**: Weather patterns and future air-quality data will be analyzed for association and temporal alignment; correlation does not establish causation.
- **Rounding**: Full floating-point precision is used during all aggregations and validation/reconciliation checks; values are rounded to `2` decimal places only during CSV export.
