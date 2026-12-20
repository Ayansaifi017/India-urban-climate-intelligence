-- ============================================================================
-- Lesson 08: Window Functions — OVER, PARTITION BY, RANK, LAG, Running SUM
-- Goal: Compute rankings, comparisons to previous rows, and running totals
-- WITHOUT collapsing rows like GROUP BY does.
-- ============================================================================

-- Q8.1: Rank months by rainfall within each city (top 3 wettest months per city).
-- @name: 08_top3_wettest_months_per_city
WITH ranked_months AS (
    SELECT
        city,
        year_month,
        season,
        total_precipitation_mm,
        RANK() OVER (
            PARTITION BY city
            ORDER BY total_precipitation_mm DESC
        ) AS rainfall_rank_in_city
    FROM monthly_weather
)
SELECT
    city,
    year_month,
    season,
    total_precipitation_mm,
    rainfall_rank_in_city
FROM ranked_months
WHERE rainfall_rank_in_city <= 3
ORDER BY city, rainfall_rank_in_city;

-- Q8.2: Month-over-month temperature change in Delhi using LAG().
-- Plain language: LAG() looks at the previous row within the same city partition.
-- @name: 08_delhi_mom_temp_change
SELECT
    city,
    year_month,
    temp_mean_c,
    LAG(temp_mean_c) OVER (
        PARTITION BY city
        ORDER BY year_month
    ) AS prev_month_temp_c,
    ROUND(
        temp_mean_c - LAG(temp_mean_c) OVER (
            PARTITION BY city
            ORDER BY year_month
        ),
        2
    ) AS mom_temp_change_c
FROM monthly_weather
WHERE city = 'Delhi'
ORDER BY year_month;

-- Q8.3: Cumulative (running) rainfall total across 2024 in Mumbai.
-- @name: 08_mumbai_2024_cumulative_rain
SELECT
    city,
    year_month,
    total_precipitation_mm AS monthly_rain_mm,
    ROUND(
        SUM(total_precipitation_mm) OVER (
            PARTITION BY city, year
            ORDER BY year_month
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ),
        2
    ) AS cumulative_2024_rain_mm
FROM monthly_weather
WHERE city = 'Mumbai'
  AND year = 2024
ORDER BY year_month;
