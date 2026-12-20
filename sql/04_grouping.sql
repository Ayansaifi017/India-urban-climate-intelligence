-- ============================================================================
-- Lesson 04: Grouping — GROUP BY and HAVING
-- Goal: Summarize metrics per category (city, season, year) and filter groups.
-- ============================================================================

-- Q4.1: Compare all cities on temperature, humidity, rainfall, and hot hours.
-- Plain language: GROUP BY puts rows with the same city into one bucket;
-- then AVG/SUM/COUNT summarize each bucket.
-- @name: 04_city_summary_from_hourly
SELECT
    city,
    COUNT(*) AS hours_count,
    ROUND(AVG(temperature_2m), 2) AS avg_temp_c,
    MIN(temperature_2m) AS min_temp_c,
    MAX(temperature_2m) AS max_temp_c,
    ROUND(AVG(relative_humidity_2m), 2) AS avg_humidity_pct,
    ROUND(SUM(precipitation), 2) AS total_precip_mm,
    SUM(CASE WHEN temperature_2m >= 40.0 THEN 1 ELSE 0 END) AS hot_hours_ge_40c
FROM hourly_weather
GROUP BY city
ORDER BY hot_hours_ge_40c DESC;

-- Q4.2: How does seasonal rainfall differ between cities?
-- @name: 04_seasonal_rainfall_by_city
SELECT
    city,
    season,
    season_order,
    days_count,
    ROUND(total_precipitation_mm, 2) AS total_precip_mm,
    ROUND(mean_annual_season_precip_mm, 2) AS avg_annual_season_precip_mm,
    ROUND(humidity_mean_pct, 2) AS avg_humidity_pct
FROM seasonal_weather
ORDER BY city, season_order;

-- Q4.3: Which city-months received more than 400 mm of rainfall?
-- Plain language: WHERE filters individual rows BEFORE grouping;
-- HAVING filters grouped totals AFTER grouping.
-- @name: 04_months_over_400mm
SELECT
    city,
    year_month,
    ROUND(SUM(total_precipitation_mm), 2) AS monthly_precip_mm
FROM daily_weather
GROUP BY city, year_month
HAVING SUM(total_precipitation_mm) > 400.0
ORDER BY monthly_precip_mm DESC;

-- Q4.4: Compare average temperature and total rainfall between 2024 and 2025 per city.
-- @name: 04_yearly_comparison_by_city
SELECT
    city,
    year,
    ROUND(AVG(temperature_2m), 2) AS avg_temp_c,
    ROUND(AVG(relative_humidity_2m), 2) AS avg_humidity_pct,
    ROUND(SUM(precipitation), 2) AS total_precip_mm
FROM hourly_weather
GROUP BY city, year
ORDER BY city, year;
