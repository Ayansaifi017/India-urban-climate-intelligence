-- ============================================================================
-- Lesson 07: CTEs (Common Table Expressions) — WITH Clauses
-- Goal: Break multi-step analytical questions into clean, readable steps.
-- ============================================================================

-- Q7.1: How did average temperature change between 2024 and 2025 in each city?
-- Plain language: Step 1 computes each city's 2024 average; Step 2 computes 2025;
-- the final query joins them to calculate the exact difference.
-- @name: 07_temp_change_2024_vs_2025
WITH avg_2024 AS (
    SELECT
        city,
        ROUND(AVG(temperature_2m), 2) AS avg_temp_2024_c,
        ROUND(SUM(precipitation), 2) AS total_rain_2024_mm
    FROM hourly_weather
    WHERE year = 2024
    GROUP BY city
),
avg_2025 AS (
    SELECT
        city,
        ROUND(AVG(temperature_2m), 2) AS avg_temp_2025_c,
        ROUND(SUM(precipitation), 2) AS total_rain_2025_mm
    FROM hourly_weather
    WHERE year = 2025
    GROUP BY city
)
SELECT
    a.city,
    a.avg_temp_2024_c,
    b.avg_temp_2025_c,
    ROUND(b.avg_temp_2025_c - a.avg_temp_2024_c, 2) AS temp_change_c,
    a.total_rain_2024_mm,
    b.total_rain_2025_mm,
    ROUND(b.total_rain_2025_mm - a.total_rain_2024_mm, 2) AS rain_change_mm
FROM avg_2024 AS a
INNER JOIN avg_2025 AS b
    ON a.city = b.city
ORDER BY temp_change_c DESC;

-- Q7.2: Prevailing wind direction per city (excluding Calm) with its share of hours.
-- @name: 07_prevailing_wind_by_city
WITH ranked_wind AS (
    SELECT
        city,
        wind_direction_compass,
        hours_count,
        pct_of_non_calm_hours,
        mean_wind_speed_kmh,
        ROW_NUMBER() OVER (
            PARTITION BY city
            ORDER BY hours_count DESC
        ) AS rn
    FROM wind_direction_distribution
    WHERE wind_direction_compass != 'Calm'
)
SELECT
    city,
    wind_direction_compass AS prevailing_direction,
    hours_count,
    pct_of_non_calm_hours,
    mean_wind_speed_kmh
FROM ranked_wind
WHERE rn = 1
ORDER BY city;
