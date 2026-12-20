# Visual Identity Specification — Premium Editorial Climate Atlas

Project: **India Urban Climate & Air Quality Intelligence**
Period: **January 2024 – December 2025** (`Open-Meteo ERA5 reanalysis, ~25–28 km grid`)
Canvas: **`1920 × 1080` (`16:9`)** | Status: **Specification & Theme Ready (awaiting approval before construction)**

---

## 1. Colour System (Theory-Led & Distinct)

### 1.1 Base & Structural Tokens
| Token | Hex | Role |
| --- | --- | --- |
| **Warm Ivory** | `#F1EDE3` | Dominant page canvas (reduces harsh glare; evokes archival atlas paper) |
| **Soft Paper** | `#F8F5EE` | Subtle elevated surface only where grouping helps (tables, tooltips) |
| **Hairline Rule** | `#D8D1C2` | `1 px` dividers and quiet table gridlines (replaces heavy card borders) |
| **Soft Charcoal** | `#292923` | Primary headlines, KPI numerals, core body copy (contrast vs. `#F1EDE3` > **12:1**) |
| **Muted Slate** | `#5D5A50` | Subtitles, axis labels, source captions, footnotes (contrast vs. `#F1EDE3` > **5.5:1**) |

### 1.2 Metric Colour Tokens (Single-Metric Charts)
| Metric Family | Primary Hex | Light Tint | Deep Shade | Where Used |
| --- | --- | --- | --- | --- |
| **Temperature / Heat** | `#B65F45` (Burnt Terracotta) | `#DFB8AC` | `#87412D` | Temp lines, heat bars, extreme heat events |
| **Rainfall / Water** | `#477C78` (Mineral Teal) | `#B0C9C7` | `#2F5653` | Precip bars, rainy days, moisture totals |
| **Seasonal Highlight** | `#9A8752` (Antique Ochre) | `#DDD4BA` | `#6E5F36` | Monsoon/seasonal accents, threshold bands |
| **Secondary / Wind** | `#776477` (Muted Plum) | `#C9BFC9` | `#524452` | Wind speed, calm/secondary context notes |

### 1.3 Separate Categorical City Palette (Multi-City Charts Only)
Designed to sit harmoniously on warm ivory **without colliding with the primary metric colours** above:

| City | Hex | Tone & Rationale |
| --- | --- | --- |
| **Delhi** | `#A64B2A` | Deep sienna (continental heat & dust character) |
| **Mumbai** | `#2C5F6E` | Coastal indigo-teal (Arabian Sea monsoon) |
| **Kolkata** | `#5E7A61` | Humid delta sage (Bay of Bengal humidity) |
| **Bengaluru** | `#8C723C` | Deccan bronze-ochre (elevated plateau moderation) |

> **Rule**: Never put all 8 colours on the same chart. Single-metric visuals use **one metric token** + light/dark tint; multi-city visuals use **only the 4 city tokens**.

---

## 2. Typography System (2 Families Only)

Both **Georgia** and **Segoe UI** are standard Windows fonts bundled with Power BI Desktop (zero web-font fallback risk).

| Element | Font Family | Size | Weight | Colour | Notes |
| --- | --- | ---: | --- | --- | --- |
| **Page Headline** | `Georgia` | `26 pt` | Bold | `#292923` | Editorial title, tight leading |
| **Kicker / Section Label** | `Segoe UI` | `9 pt` | SemiBold | `#5D5A50` | **UPPERCASE**, letter-spaced feel |
| **KPI Numeral** | `Georgia` | `30 pt` | Bold | `#292923` | Confident serif numerals on `#F1EDE3` canvas |
| **KPI Unit / Sub-label** | `Segoe UI` | `9.5 pt` | Regular | `#5D5A50` | Directly below numeral |
| **Chart Title** | `Georgia` | `13 pt` | Bold | `#292923` | Concise takeaway headline |
| **Chart Subtitle / Unit** | `Segoe UI` | `9.5 pt` | Italic | `#5D5A50` | Units + filter context |
| **Axis & Data Labels** | `Segoe UI` | `9 pt` | Regular | `#3A3932` | No bold clutter on axes |
| **Footer / Caveat** | `Segoe UI` | `8.5 pt` | Italic | `#5D5A50` | ERA5 `~25–28 km` & 2-year note |

---

## 3. Grid, Spacing & Editorial Restraint

- **Outer margins**: `40 px` left/right, `28 px` top/bottom (generous breathing room).
- **Column grid**: `12`-column layout (`1840 px` active width, `20 px` gutters).
- **Minimal framing**: No identical white rounded boxes around every chart. Sit visuals directly on **`#F1EDE3`** warm ivory, separated by **`1 px` hairline rules (`#D8D1C2`)**; reserve **`#F8F5EE`** subtle surface fills strictly for dense tables and callout notes.
- **Zero**: drop shadows, 3D effects, gradients, pie charts, heavy dark headers.

---

## 4. Page-by-Page Art Direction

### Page 1 — Executive Overview *(Editorial Opening Spread)*
- **Top bar (`y: 28–116`)**: Uppercase kicker `INDIA URBAN CLIMATE ATLAS  ·  JANUARY 2024 – DECEMBER 2025`, Georgia headline *Four Cities, Two Years of Weather*, 3 minimal borderless slicers aligned right (`city`, `Year`, `Season`), single hairline rule underneath.
- **KPI Strip (`y: 132–248`)**: 5 **open-canvas serif numerals** separated by thin vertical hairlines (`Avg Temp`, `Total Rain`, `Avg Humidity`, `Rainy Days`, `Extreme Event Candidates`) — no boxes!
- **Asymmetric Main Focal Area (`y: 276–690`)**:
  - **Left 7 cols** (`1064 px`): Dominant *Total Rainfall by City* column chart (`#477C78` mineral teal, clean direct data labels, no horizontal gridlines).
  - **Right 5 cols** (`756 px`): Stacked *Average Temperature by City* bar chart (`#B65F45` burnt terracotta) above a crisp 3-line editorial lead note (*Key Takeaways*).
- **Lower Strip (`y: 716–1012`)**: Full-width hairline-ruled **City Weather Scorecard** table on `#F8F5EE` soft paper.
- **Footer (`y: 1024–1052`)**: `Source: Open-Meteo ERA5 reanalysis (~25–28 km grid). Two-year window (Jan 2024 – Dec 2025) reflects short-term variability, not long-term climate trends.`

### Page 2 — Climate & Seasonal Analysis *(Chart-Led Temporal Spread)*
- **Header (`y: 28–116`)**: Consistent kicker + Georgia headline *Rhythms of Heat, Monsoon & Season* + synced slicers.
- **Upper Band (`y: 136–556`)**: Wide **8-col** *Monthly Mean Temperature (°C)* line chart (4 harmonious city hues) + **4-col** *2025 vs 2024 YoY Summary* editorial column (clean typography + subtle terracotta/teal deltas).
- **Lower Band (`y: 584–1000`)**: Equal **6-col / 6-col** pair — *Monthly Total Rainfall (mm)* column chart (mineral teal family) and *Seasonal Rainfall Contribution (%)* 100% stacked bar (ochre/teal/terracotta/plum seasonal sequence).
- **Footer (`y: 1024–1052`)**: 2-year comparison caveat (leap year 2024 vs 2025; YoY blank in 2024).

### Page 3 — City Comparison & Extreme Weather *(Data Investigation Dossier)*
- **Header (`y: 28–116`)**: Consistent kicker + Georgia headline *Extremes, Thresholds & Wind Regimes* + synced slicers + subtle local `event_type` slicer.
- **Upper Band (`y: 136–548`)**: **7-col** *Extreme Event Candidates by City & Type* (stacked horizontal bar) + **5-col** *Extreme Events by Season* column chart.
- **Lower Band (`y: 576–1000`)**: **5-col** *Wind Direction Distribution (% of Non-Calm Hours)* (muted plum family; `Year`/`Season` slicers set to **Edit interactions → None**) + **7-col** *Notable Extreme Weather Events* investigative table on `#F8F5EE`.
- **Footer (`y: 1024–1052`)**: Hourly event-candidate grain note + calm-wind exclusion note.

---

## 5. Technical Note
- Theme file: [india_urban_climate_atlas_theme.json](file:///c:/projects/india-urban-intelligence/powerbi/theme/india_urban_climate_atlas_theme.json)
- All 16 DAX measures, 5 star-schema relationships, original `.pbix`, and backups remain completely untouched.
- Visual rendering of `Georgia` / `Segoe UI` and screenshots can only be verified once opened inside Power BI Desktop.
