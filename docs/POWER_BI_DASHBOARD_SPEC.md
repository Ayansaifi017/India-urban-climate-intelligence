# Power BI Stage 4 — Dashboard Design Specification

Project: **India Urban Climate & Air Quality Intelligence**
Canvas: **`1920 × 1080` (`16:9`, FitToPage)** — matches existing PBIR `page.json`
Status: **Design Specification Only** (awaiting review before modifying report)

---

## 1. Existing Report Structure Inspected
- **Report folder**: `powerbi/india_urban_weather.Report/definition/`
- **Pages**: 1 empty page (`e96a58e15034b02a1107`, `"Page 1"`, `1920 × 1080`)
- **Semantic model**: 17/17 checks `PASS` — 5 active `1:*` Single-direction relationships, `Dim_Date` marked as Date Table, 16 verified measures in `_Measures`.

---

## 2. Visual Theme & Design Standards

| Element | Specification |
| --- | --- |
| **Background** | Light neutral canvas `#F4F6F9`; white visual cards `#FFFFFF` with `1px` border `#D9E1F2` |
| **Primary accent** | Deep Navy `#1F4E78` (headers, titles, rainfall bars) |
| **Secondary accents** | Slate Blue `#2E75B6` (Mumbai / wet), Warm Amber `#ED7D31` (Delhi / heat), Teal `#1E8E8E` (Kolkata / humid), Sage `#70AD47` (Bengaluru / cool) |
| **Typography** | `Segoe UI`: Page title `22 pt Bold`, Subtitle `10 pt`, Card KPI `24 pt Bold`, Visual title `12 pt SemiBold`, Data labels `9 pt` |
| **Spacing** | `24 px` outer margins, `16 px` gutters between cards |
| **Restraint** | No pie/3D charts, no dual-axis clutter, zero decorative icons unrelated to data |

---

## 3. Page 1: Executive Overview

**Goal**: Answer *How do the four cities compare overall in temperature, rainfall, humidity, and wind across 2024–2025?*

### Header & Slicer Bar (`y: 0–130`)
- **Title**: `India Urban Climate Intelligence — Executive Overview`
- **Subtitle**: `ERA5 Reanalysis (2024–2025) | Delhi, Mumbai, Bengaluru & Kolkata | ~0.25° grid-cell estimates`
- **Slicers** (top right, horizontal dropdowns, **sync across all 3 pages**):
  - `Dim_City[city]` (multi-select)
  - `Dim_Date[Year]` (`2024`, `2025`)
  - `Dim_Date[Season]` (`Winter`, `Pre-monsoon`, `Monsoon`, `Post-monsoon`)

### Row 1: KPI Cards (`y: 146–270`, 5 equal cards)
1. **Avg Temperature**: `_Measures[Avg Temperature (°C)]` (`25.74 °C` overall)
2. **Total Rainfall**: `_Measures[Total Precipitation (mm)]` (`12,168.9 mm` overall)
3. **Avg Humidity**: `_Measures[Avg Humidity (%)]` (`73.93 %` overall)
4. **Rainy Days (City-Days)**: `_Measures[Rainy Days]` (`1,448`)
5. **Extreme Event Candidates**: `_Measures[Extreme Event Candidates]` (`2,876`)

### Row 2: Core City Comparisons (`y: 286–640`, 2 visuals)
- **Left (Clustered Column Chart)**: *Total Rainfall (mm) by City*
  - X-axis: `Dim_City[city]` | Y-axis: `[Total Precipitation (mm)]` (sorted desc)
  - Data labels ON (`#,##0.0 mm`)
- **Right (Clustered Bar Chart)**: *Average Temperature (°C) by City*
  - Y-axis: `Dim_City[city]` | X-axis: `[Avg Temperature (°C)]`
  - Axis starts at `0°C` (or clearly annotated min/max subtitle to avoid exaggeration)

### Row 3: Compact Scorecard & Takeaway Footer (`y: 656–1056`)
- **Left (Table Visual)**: *City Weather Scorecard*
  - Columns: `Dim_City[city]`, `[Avg Temperature (°C)]`, `[Min Temperature (°C)]`, `[Max Temperature (°C)]`, `[Avg Humidity (%)]`, `[Total Precipitation (mm)]`, `[Rainy Days]`, `[Avg Wind Speed (km/h)]`, `[City Rank - Avg Temperature]`, `[City Rank - Total Rainfall]`
- **Right (Text Box)**: *Key Insights & Caveat*
  - Mumbai is warmest (`27.32°C`) & wettest (`4,333.8 mm`); Kolkata is most humid (`80.12%`); Delhi has peak heat (`46.5°C`); Bengaluru is coolest (`23.97°C`).
  - *Caveat: 2024–2025 ERA5 reanalysis data (~25–28 km grid cells), not single street-level stations.*

---

## 4. Page 2: Climate & Seasonal Analysis

**Goal**: Answer *How do temperature, rainfall, and humidity change across months, seasons, and years (2024 vs 2025)?*

### Header & Slicer Bar (`y: 0–130`)
- Same synced slicers (`Dim_City[city]`, `Dim_Date[Year]`, `Dim_Date[Season]`).

### Row 1: Monthly Trends (`y: 146–560`, 2 visuals)
- **Left (Line Chart)**: *Monthly Mean Temperature (°C) by City*
  - X-axis: `Dim_Date[Month Name]` (sorted by `Month Number`)
  - Legend: `Dim_City[city]` | Y-axis: `[Avg Temperature (°C)]`
- **Right (Clustered Column Chart)**: *Monthly Total Rainfall (mm) by City*
  - X-axis: `Dim_Date[Month Name]` | Legend: `Dim_City[city]` | Y-axis: `[Total Precipitation (mm)]`

### Row 2: Seasonal Comparison & YoY (`y: 576–1000`, 2 visuals)
- **Left (100% Stacked Column Chart)**: *Seasonal Share of Total Rainfall by City*
  - X-axis: `Dim_City[city]` | Legend: `Dim_Date[Season]` (sorted by `Season Order`) | Y-axis: `[Total Precipitation (mm)]`
- **Right (Clustered Column Chart)**: *2025 vs 2024 Temperature & Rainfall Delta (YoY)*
  - Subtitle: `Filter Year = 2025 to view YoY (BLANK in 2024 — no 2023 baseline)`
  - Matrix/Table showing `Dim_City[city]`, `[Prev Year Avg Temp (°C)]`, `[Avg Temperature (°C)]`, `[YoY Temp Change (°C)]`, `[Prev Year Precipitation (mm)]`, `[Total Precipitation (mm)]`, `[YoY Rain Change (mm)]`, `[YoY Rain Change (%)]`

### Footer Note (`y: 1012–1056`)
- *Methodological note: Two-year comparison (2024 leap year vs 2025) shows short-term variability, not a long-term climate trend.*

---

## 5. Page 3: City Comparison & Extreme Weather

**Goal**: Answer *Which cities experience extreme weather candidates, and how do wind directions compare?*

### Header & Slicer Bar (`y: 0–130`)
- Same synced slicers + additional local slicer for `Fact_ExtremeEvents[event_type]` (affects only Extreme Events visuals).

### Row 1: Extreme Events (`y: 146–560`, 2 visuals)
- **Left (Stacked Bar Chart)**: *Extreme Weather Event Candidates by City & Type*
  - Y-axis: `Dim_City[city]` | Legend: `Fact_ExtremeEvents[event_type]` | X-axis: `[Extreme Event Candidates]`
- **Right (Column Chart)**: *Extreme Event Candidates by Season*
  - X-axis: `Dim_Date[Season]` | Legend: `Dim_City[city]` | Y-axis: `[Extreme Event Candidates]`

### Row 2: Wind Distribution & Event Detail (`y: 576–1000`, 2 visuals)
- **Left (Clustered Column Chart)**: *Wind Direction Distribution (% of Non-Calm Hours)*
  - X-axis: `Fact_WindDistribution[wind_direction_compass]` (sorted by `compass_order`, filter out `Calm`)
  - Legend: `Dim_City[city]` | Y-axis: `Fact_WindDistribution[pct_of_non_calm_hours]`
- **Right (Table Visual)**: *Top Extreme Weather Event Candidates*
  - Columns: `Dim_City[city]`, `Fact_ExtremeEvents[time]`, `Fact_ExtremeEvents[event_type]`, `Fact_ExtremeEvents[observed_value]`, `Fact_ExtremeEvents[unit]`, `Fact_ExtremeEvents[city_threshold]`
  - Default sort: `observed_value` DESC

### Footer Note (`y: 1012–1056`)
- *Note: `Fact_ExtremeEvents` is hourly event-candidate grain (one hour can trigger multiple rules). Wind percentages exclude 2 calm hours (wind_speed = 0).*

---

## 6. Cross-Filtering & Interaction Rules
- Slicers use **Edit Interactions → Filter** (not Highlight) on tables, cards, and line charts.
- Clicking a city in a bar chart **filters** other visuals on that page cleanly.
- Do **not** place `Fact_DailyWeather` rainfall measures inside the `Fact_ExtremeEvents` detail table (granularity mismatch).
