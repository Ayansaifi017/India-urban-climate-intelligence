-- ============================================================================
-- Lesson 03: Aggregations — COUNT, SUM, AVG, MIN, and MAX
-- Goal: Collapse many rows into single summary numbers.
-- ============================================================================

-- Q3.1: Overall dataset KPI summary across all 4 cities (2024-2025).
-- Plain language: COUNT counts rows, SUM adds values, AVG computes the mean,
-- and MIN/MAX find the lowest and highest observed values.
-- @name: 03_overall_kpis
SELECT
    COUNT(*) AS total_hourly_rows,
    ROUND(AVG(temperature_2m), 2) AS overall_avg_temp_c,
    MIN(temperature_2m) AS overall_min_temp_c,
    MAX(temperature_2m) AS overall_max_temp_c,
    ROUND(AVG(relative_humidity_2m), 2) AS overall_avg_humidity_pct,
    ROUND(SUM(precipitation), 2) AS overall_total_precip_mm,
    MAX(wind_speed_10m) AS overall_max_wind_kmh
FROM hourly_weather;

-- Q3.2: How many total rainy hours (precipitation > 0) occurred across the dataset?
-- @name: 03_rainy_hours_count
SELECT
    COUNT(*) AS rainy_hours,
    ROUND(SUM(precipitation), 2) AS total_rain_mm,
    ROUND(AVG(precipitation), 2) AS avg_rain_per_rainy_hour_mm,
    MAX(precipitation) AS max_hourly_rain_mm
FROM hourly_weather
WHERE precipitation > 0.0;

-- Q3.3: Count how many hourly records are hot (>= 40 C) in Delhi alone.
-- @name: 03_delhi_hot_hours
SELECT
    COUNT(*) AS delhi_hot_hours_ge_40c,
    MIN(date) AS first_hot_date,
    MAX(date) AS last_hot_date,
    MAX(temperature_2m) AS peak_temp_c
FROM hourly_weather
WHERE city = 'Delhi'
  AND temperature_2m >= 40.0;
