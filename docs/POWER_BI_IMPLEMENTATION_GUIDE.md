# Power BI Stage 2 — Data Model Implementation Guide

Project: **India Urban Climate & Air Quality Intelligence**
Approved design: [POWER_BI_DATA_MODEL.md](POWER_BI_DATA_MODEL.md)
Power Query M scripts: `powerbi/queries/*.pq`
Validation script & report: `powerbi/validation/`

> **Important**: This stage prepares the complete **data model only** (no DAX measures, no dashboard visuals yet).

---

## 1. Exact Steps in Power BI Desktop

1. **Disable Auto Date/Time** (recommended before importing):
   - Go to **File → Options and settings → Options → Current File → Data Load**.
   - Uncheck **Auto date/time**. Click **OK**.
2. **Import each Power Query M script** (5 queries):
   - Go to **Home → Transform data** (opens Power Query Editor).
   - For each file in `powerbi/queries/`:
     - Click **New Source → Blank Query**.
     - Click **Advanced Editor**, replace the contents with the full contents of the `.pq` file, and click **Done**.
     - Rename the query in the right pane to match the filename exactly:
       1. `Dim_City` ← `powerbi/queries/Dim_City.pq` (`4` rows × `4` cols)
       2. `Dim_Date` ← `powerbi/queries/Dim_Date.pq` (`731` rows × `10` cols)
       3. `Fact_DailyWeather` ← `powerbi/queries/Fact_DailyWeather.pq` (`2,924` rows × `15` cols)
       4. `Fact_ExtremeEvents` ← `powerbi/queries/Fact_ExtremeEvents.pq` (`2,876` rows × `15` cols)
       5. `Fact_WindDistribution` ← `powerbi/queries/Fact_WindDistribution.pq` (`34` rows × `8` cols)
   - Click **Home → Close & Apply**.
3. **Mark `Dim_Date` as the Date Table**:
   - In **Table View** or **Report View**, select `Dim_Date`.
   - Go to **Table tools → Mark as date table → Date**. Click **OK**.
4. **Set Sort-by Columns** (prevents alphabetical sorting):
   - `Dim_Date[Month Name]` → **Column tools → Sort by column → `Month Number`**
   - `Dim_Date[Season]` → **Column tools → Sort by column → `Season Order`**
   - `Fact_WindDistribution[wind_direction_compass]` → **Column tools → Sort by column → `compass_order`**
5. **Create Relationships in Model View** (all **Active**, **One-to-Many**, **Single** cross-filter direction):
   - `Dim_City[city]` (`1`) → `Fact_DailyWeather[city]` (`*`) — **Single**
   - `Dim_Date[Date]` (`1`) → `Fact_DailyWeather[date]` (`*`) — **Single**
   - `Dim_City[city]` (`1`) → `Fact_ExtremeEvents[city]` (`*`) — **Single**
   - `Dim_Date[Date]` (`1`) → `Fact_ExtremeEvents[date]` (`*`) — **Single**
   - `Dim_City[city]` (`1`) → `Fact_WindDistribution[city]` (`*`) — **Single**
6. **Hide Technical Key Columns from Report View** (right-click → *Hide in report view*):
   - On `Fact_DailyWeather`: hide `city`, `date`
   - On `Fact_ExtremeEvents`: hide `city`, `date`
   - On `Fact_WindDistribution`: hide `city`, `compass_order`
   - On `Dim_Date`: hide `Season Order` (keep `Month Number` visible or hide once sorting is set)
   *(Always filter visuals using `Dim_City[city]` and `Dim_Date[...]`!)*
7. **Save the file as**: `powerbi/india_urban_weather.pbix`

---

## 2. Granularity & Caveats to Keep Visible

- **Daily vs. Hourly granularity**: `Fact_DailyWeather` contains **daily** summaries (1 row per city-day). `Fact_ExtremeEvents` contains **hourly** event candidates (multiple rows can share the same city-day). Never mix `Fact_DailyWeather` rainfall sums inside a detail table displaying `Fact_ExtremeEvents`.
- **Precipitation aggregation**: Always summarize `total_precipitation_mm` with **SUM**, never **AVERAGE**.
- **Calm wind NULLs**: `Fact_WindDistribution[pct_of_non_calm_hours]` is intentionally `NULL` for `Calm` rows (`Delhi`, `Mumbai`). Do not replace with `0`.
- **ERA5 reanalysis caveat**: Data represents `~0.25°` (`~25–28 km`) grid cells from Open-Meteo ERA5 reanalysis, not single street-level weather stations.
- **2-year anomaly baseline**: `temp_anomaly_mean_c` is relative to each city's `2024–2025` monthly mean, not a WMO 30-year climatological normal.
