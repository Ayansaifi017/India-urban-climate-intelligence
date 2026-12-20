-- ============================================================================
-- Lesson 01: Basic Queries — SELECT, DISTINCT, and LIMIT
-- Goal: Learn how to read columns, find unique values, and preview rows.
-- ============================================================================

-- Q1.1: Preview the first 5 hourly observations.
-- Plain language: SELECT picks which columns to show; FROM picks the table;
-- LIMIT caps how many rows SQL returns so your screen stays readable.
-- @name: 01_preview_hourly
SELECT
    city,
    time,
    temperature_2m,
    relative_humidity_2m,
    precipitation,
    season
FROM hourly_weather
LIMIT 5;

-- Q1.2: Which cities are included in the database?
-- Plain language: DISTINCT removes duplicate values and returns each unique city once.
-- @name: 01_distinct_cities
SELECT DISTINCT city
FROM city_comparison
ORDER BY city;

-- Q1.3: What unique Indian meteorological seasons exist in our dataset?
-- @name: 01_distinct_seasons
SELECT DISTINCT
    season_order,
    season
FROM seasonal_weather
ORDER BY season_order;

-- Q1.4: View the executive city comparison snapshot (4 rows).
-- @name: 01_city_snapshot
SELECT
    city,
    temp_mean_c,
    humidity_mean_pct,
    total_precipitation_mm,
    prevailing_wind_direction
FROM city_comparison;
