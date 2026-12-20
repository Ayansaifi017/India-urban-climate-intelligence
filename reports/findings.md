# Analytical Findings — India Urban Climate & Air Quality Intelligence

**Study Period:** January 1, 2024 – December 31, 2025 (`731` days, leap year 2024 included; `70,176` hourly observations = `17,544` hours per city)  
**Data Source:** Open-Meteo ERA5 reanalysis (`~25–28 km` grid resolution)  
**Cities:** Delhi, Mumbai, Kolkata, Bengaluru

> **Important Scope & Caveat:** Two years of reanalysis data (**2024–2025**) capture short-term weather variability and seasonal structure. They **cannot** establish long-term climate trends or attribute causality. Air quality (AQI) analysis was **not** part of this completed phase.

---

## Executive Summary of Overall KPIs (2024–2025)

| Metric | Value | Source |
| --- | ---: | --- |
| Total Hourly Observations | `70,176` | `sql/results/03_overall_kpis.csv` |
| Overall Average Temperature | `25.74 °C` | `sql/results/03_overall_kpis.csv` |
| Overall Temperature Range | `4.7 °C` to `46.5 °C` | `sql/results/03_overall_kpis.csv` |
| Overall Average Humidity | `73.93 %` | `sql/results/03_overall_kpis.csv` |
| Combined Total Precipitation | `12,168.9 mm` | `sql/results/03_overall_kpis.csv` |
| Maximum Recorded Hourly Wind Speed | `44.5 km/h` | `sql/results/03_overall_kpis.csv` |

---

## Eight Evidence-Backed Findings

### 1. Mumbai Is the Warmest City on Average, While Delhi Experiences the Widest Temperature Extremes
- **Period:** Jan 2024 – Dec 2025 (`sql/results/04_city_summary_from_hourly.csv`)
- **Evidence:** Mumbai recorded the highest mean temperature (`27.32 °C`) within a narrow range (`16.9 °C` to `37.4 °C`, spread `20.5 °C`). Delhi averaged `24.98 °C`—cooler overall—but spanned `4.7 °C` to `46.5 °C` (spread `41.8 °C`), more than double Mumbai's range. Bengaluru was the coolest on average (`23.97 °C`, range `12.8 °C` to `37.4 °C`), and Kolkata averaged `26.69 °C` (`10.0 °C` to `42.9 °C`).
- **Interpretation:** Observation shows continental-style thermal variability in Delhi compared with moderated temperatures in coastal Mumbai and higher-elevation Bengaluru.

### 2. Extreme Hourly Heat (≥ 40 °C) Is Heavily Concentrated in Delhi
- **Period:** Jan 2024 – Dec 2025 (`sql/results/04_city_summary_from_hourly.csv`)
- **Evidence:** Delhi logged **`428` hours** at or above `40 °C`, compared with **`16` hours** in Kolkata and **`0` hours** in both Mumbai and Bengaluru.
- **Interpretation:** While average temperature places Mumbai ahead of Delhi, acute hourly heat-exposure thresholds are almost exclusively a Delhi phenomenon among these four cities in this two-year window.

### 3. Mumbai and Kolkata Received More Than Double Delhi's Rainfall
- **Period:** Jan 2024 – Dec 2025 (`sql/results/04_city_summary_from_hourly.csv`)
- **Evidence:** Two-year precipitation totals were **`4,333.8 mm`** in Mumbai, **`3,849.9 mm`** in Kolkata, **`2,247.3 mm`** in Bengaluru, and **`1,737.9 mm`** in Delhi.
- **Interpretation:** Mumbai recorded roughly **`2.49×`** Delhi's total precipitation over the study period, underscoring major urban drainage and water-management differences across regions.

### 4. Monsoon Concentration Exceeds 86% in Mumbai and Delhi, vs. 52.8% in Bengaluru
- **Period:** Jan 2024 – Dec 2025 (`sql/results/05_seasonal_share_of_total_rain.csv`)
- **Evidence:**
  - **Mumbai:** `3,887.0 mm` (`89.69%`) in Monsoon; `0.7 mm` (`0.02%`) in Winter.
  - **Delhi:** `1,499.7 mm` (`86.29%`) in Monsoon; `90.8 mm` (`5.22%`) in Pre-monsoon.
  - **Kolkata:** `2,785.7 mm` (`72.36%`) in Monsoon; `674.9 mm` (`17.53%`) in Pre-monsoon.
  - **Bengaluru:** `1,187.5 mm` (`52.84%`) in Monsoon; `478.6 mm` (`21.30%`) Pre-monsoon; `476.5 mm` (`21.20%`) Post-monsoon.
- **Interpretation:** Rainfall in Mumbai and Delhi is overwhelmingly concentrated inside the four-month Monsoon season, whereas Bengaluru's rainfall is distributed much more evenly across three seasons.

### 5. Kolkata Is Consistently the Most Humid City; Delhi Sees the Driest Pre-Monsoon
- **Period:** Jan 2024 – Dec 2025 (`sql/results/04_city_summary_from_hourly.csv`, `sql/results/04_seasonal_rainfall_by_city.csv`)
- **Evidence:** Overall average relative humidity was **`80.12%`** in Kolkata, **`75.07%`** in Mumbai, **`72.06%`** in Bengaluru, and **`68.49%`** in Delhi. Seasonally, Delhi dropped to **`47.34%`** in Pre-monsoon, while Mumbai (`86.91%`) and Kolkata (`86.15%`) peaked in Monsoon.
- **Interpretation:** High humidity combined with warm temperatures defines Kolkata's and Mumbai's seasonal profile, while Delhi alternates sharply between dry Pre-monsoon heat and humid Monsoon/Winter conditions.

### 6. Distinct Prevailing Wind Regimes Across All Four Cities
- **Period:** Full period, Jan 2024 – Dec 2025 (`sql/results/07_prevailing_wind_by_city.csv`; non-calm hours)
- **Evidence:**
  - **Bengaluru:** **W** (`5,719` hours, `32.60%` of non-calm hours, mean `14.62 km/h`)
  - **Delhi:** **NW** (`5,582` hours, `31.82%` of non-calm hours, mean `9.93 km/h`)
  - **Kolkata:** **S** (`4,698` hours, `26.78%` of non-calm hours, mean `10.45 km/h`)
  - **Mumbai:** **SW** (`4,272` hours, `24.35%` of non-calm hours, mean `16.03 km/h`)
- **Interpretation:** Each city exhibits a different dominant direction consistent with its geographic setting; note that `Fact_WindDistribution` is a full-period aggregate and cannot resolve seasonal or daily wind shifts.

### 7. All Four Cities Recorded Slightly Lower Annual Mean Temperatures in 2025 Than 2024
- **Period:** 2024 vs. 2025 (`sql/results/04_yearly_comparison_by_city.csv`)
- **Evidence:**
  - **Bengaluru:** `24.58 °C → 23.35 °C` (`−1.23 °C`)
  - **Kolkata:** `26.90 °C → 26.47 °C` (`−0.43 °C`)
  - **Delhi:** `25.17 °C → 24.78 °C` (`−0.39 °C`)
  - **Mumbai:** `27.47 °C → 27.17 °C` (`−0.30 °C`)
- **Interpretation:** This is a short-term year-over-year observation between a single leap year (2024) and the following year (2025). It must **not** be interpreted as a cooling trend.

### 8. Year-over-Year Rainfall Diverged Regionally Between 2024 and 2025
- **Period:** 2024 vs. 2025 (`sql/results/04_yearly_comparison_by_city.csv`)
- **Evidence:**
  - **Mumbai:** `2,099.0 mm → 2,234.8 mm` (`+135.8 mm`, **`+6.5%`**)
  - **Kolkata:** `1,875.5 mm → 1,974.4 mm` (`+98.9 mm`, **`+5.3%`**)
  - **Delhi:** `896.2 mm → 841.7 mm` (`−54.5 mm`, **`−6.1%`**)
  - **Bengaluru:** `1,215.7 mm → 1,031.6 mm` (`−184.1 mm`, **`−15.1%`**)
- **Interpretation:** While the two wetter coastal/delta cities saw modest precipitation increases in 2025, Delhi and Bengaluru recorded lower totals. Again, two years cannot establish whether this reflects recurring variability or any longer-term shift.

---

## Extreme-Weather Candidates Note
Hourly records in `Fact_ExtremeEvents` are **statistical and rule-based candidates** (threshold/IQR flags), **not** confirmed severe weather events, disasters, or official meteorological warnings. IQR outliers are not automatically data errors and should be inspected alongside surrounding hourly context.

## Why Two Years Cannot Establish a Climate Trend
Standard climate normals (e.g., WMO guidelines) require **30-year** baselines to separate long-term signals from inter-annual variability such as ENSO, monsoon timing shifts, and single-year anomalies. With only **2024 (leap year, 366 days)** and **2025 (365 days)**, this project establishes an exploratory baseline and comparative analytics pipeline—not trend attribution.
