-- ============================================================================
-- Lesson 06: Subqueries — Queries Inside Queries
-- Goal: Use the result of one query as a filter or reference inside another.
-- ============================================================================

-- Q6.1: Scalar subquery — Find all cities with mean humidity ABOVE the 4-city average.
-- Plain language: The inner query computes one single number (the 4-city mean);
-- the outer query compares every city against that number.
-- @name: 06_cities_above_avg_humidity
SELECT
    city,
    humidity_mean_pct,
    ROUND((SELECT AVG(humidity_mean_pct) FROM city_comparison), 2) AS four_city_avg_humidity_pct
FROM city_comparison
WHERE humidity_mean_pct > (SELECT AVG(humidity_mean_pct) FROM city_comparison)
ORDER BY humidity_mean_pct DESC;

-- Q6.2: Correlated subquery — Which month is the wettest in each city?
-- Plain language: For each row in monthly_weather, the inner query finds the
-- highest monthly rainfall for THAT SAME city.
-- @name: 06_wettest_month_per_city
SELECT
    m.city,
    m.year_month,
    m.month_name,
    m.season,
    m.total_precipitation_mm,
    m.rainy_days
FROM monthly_weather AS m
WHERE m.total_precipitation_mm = (
    SELECT MAX(m2.total_precipitation_mm)
    FROM monthly_weather AS m2
    WHERE m2.city = m.city
)
ORDER BY m.total_precipitation_mm DESC;

-- Q6.3: IN subquery — Count rainy days in the single wettest city overall.
-- @name: 06_wettest_city_monthly_breakdown
SELECT
    city,
    year_month,
    season,
    total_precipitation_mm,
    rainy_days
FROM monthly_weather
WHERE city IN (
    SELECT city
    FROM city_comparison
    WHERE total_precip_rank = 1
)
ORDER BY year_month;
