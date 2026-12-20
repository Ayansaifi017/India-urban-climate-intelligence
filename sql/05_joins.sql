-- ============================================================================
-- Lesson 05: Joins — INNER JOIN and LEFT JOIN
-- Goal: Combine related tables using shared keys like city.
-- ============================================================================

-- Q5.1: INNER JOIN — Seasonal rainfall alongside each city's overall 2-year total
-- so we can calculate what percentage of each city's rain falls in each season.
-- @name: 05_seasonal_share_of_total_rain
SELECT
    s.city,
    s.season,
    s.total_precipitation_mm AS season_precip_mm,
    c.total_precipitation_mm AS city_total_precip_mm,
    ROUND((s.total_precipitation_mm / c.total_precipitation_mm) * 100.0, 2) AS pct_of_city_rain
FROM seasonal_weather AS s
INNER JOIN city_comparison AS c
    ON s.city = c.city
ORDER BY s.city, s.season_order;

-- Q5.2: LEFT JOIN — Check which cities have 'Calm' wind hours (wind_speed = 0).
-- Plain language: LEFT JOIN keeps ALL 4 cities from city_comparison even when
-- no matching 'Calm' row exists in wind_direction_distribution (shown as NULL/0).
-- @name: 05_left_join_calm_wind_hours
SELECT
    c.city,
    c.prevailing_wind_direction,
    COALESCE(w.hours_count, 0) AS calm_hours_found,
    w.pct_of_all_hours AS calm_pct_of_all_hours
FROM city_comparison AS c
LEFT JOIN wind_direction_distribution AS w
    ON c.city = w.city
   AND w.wind_direction_compass = 'Calm'
ORDER BY c.city;

-- Q5.3: INNER JOIN — Extreme weather event counts enriched with city elevation.
-- @name: 05_extreme_events_with_city_meta
SELECT
    c.city,
    c.elevation_m,
    e.event_type,
    COUNT(*) AS event_count
FROM extreme_weather_events AS e
INNER JOIN city_comparison AS c
    ON e.city = c.city
GROUP BY c.city, c.elevation_m, e.event_type
ORDER BY c.city, event_count DESC;
