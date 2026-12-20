-- ============================================================================
-- Lesson 02: Filtering & Sorting — WHERE and ORDER BY
-- Goal: Narrow rows to what matters and sort them in meaningful order.
-- ============================================================================

-- Q2.1: Which city has the highest average temperature?
-- Plain language: ORDER BY ... DESC sorts from largest to smallest.
-- @name: 02_highest_avg_temp_city
SELECT
    city,
    temp_mean_c,
    temp_min_c,
    temp_max_c
FROM city_comparison
ORDER BY temp_mean_c DESC;

-- Q2.2: Which city receives the most rainfall (2024-2025 total)?
-- @name: 02_most_rainfall_city
SELECT
    city,
    total_precipitation_mm,
    mean_annual_precip_mm,
    rainy_days
FROM city_comparison
ORDER BY total_precipitation_mm DESC;

-- Q2.3: Top 10 hottest recorded hours across all cities.
-- Plain language: WHERE filters rows BEFORE sorting.
-- @name: 02_top10_hottest_hours
SELECT
    city,
    time,
    season,
    temperature_2m,
    relative_humidity_2m,
    wind_speed_10m
FROM hourly_weather
WHERE temperature_2m >= 40.0
ORDER BY temperature_2m DESC, time ASC
LIMIT 10;

-- Q2.4: Show rainy monsoon days in Mumbai with at least 40 mm of rain.
-- Plain language: AND requires both conditions to be true at the same time.
-- @name: 02_mumbai_heavy_monsoon_days
SELECT
    date,
    season,
    temp_mean_c,
    humidity_mean_pct,
    total_precipitation_mm,
    wind_speed_max_kmh
FROM daily_weather
WHERE city = 'Mumbai'
  AND season = 'Monsoon'
  AND total_precipitation_mm >= 40.0
ORDER BY total_precipitation_mm DESC
LIMIT 10;

-- Q2.5: Find calm wind hours (wind_speed_10m = 0).
-- Analytical note: Direction is nominal when speed is zero, so we label it 'Calm'.
-- @name: 02_calm_wind_hours
SELECT
    city,
    time,
    wind_speed_10m,
    wind_direction_10m,
    wind_direction_compass
FROM hourly_weather
WHERE wind_speed_10m = 0.0
ORDER BY city, time;
