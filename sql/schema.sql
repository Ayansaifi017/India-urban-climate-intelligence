-- ============================================================================
-- India Urban Climate & Air Quality Intelligence
-- SQLite Database Schema (data/india_urban_intelligence.db)
--
-- Source: data/processed/analytics/*.csv (read-only; never modified)
-- Period: 2024-01-01 to 2025-12-31 (Asia/Kolkata, ERA5 reanalysis)
-- ============================================================================

PRAGMA foreign_keys = ON;

DROP TABLE IF EXISTS extreme_weather_events;
DROP TABLE IF EXISTS wind_direction_distribution;
DROP TABLE IF EXISTS seasonal_weather;
DROP TABLE IF EXISTS monthly_weather;
DROP TABLE IF EXISTS daily_weather;
DROP TABLE IF EXISTS hourly_weather;
DROP TABLE IF EXISTS city_comparison;

-- 1. Dimension / Profile Table: 1 row per city (4 rows)
CREATE TABLE city_comparison (
    city TEXT PRIMARY KEY,
    grid_latitude REAL NOT NULL,
    grid_longitude REAL NOT NULL,
    elevation_m REAL NOT NULL,
    hours_count INTEGER NOT NULL,
    days_count INTEGER NOT NULL,
    temp_mean_c REAL NOT NULL,
    temp_min_c REAL NOT NULL,
    temp_max_c REAL NOT NULL,
    temp_range_c REAL NOT NULL,
    temp_std_c REAL NOT NULL,
    humidity_mean_pct REAL NOT NULL,
    dew_point_mean_c REAL NOT NULL,
    total_precipitation_mm REAL NOT NULL,
    mean_annual_precip_mm REAL NOT NULL,
    rainy_hours INTEGER NOT NULL,
    rainy_hours_pct REAL NOT NULL,
    rainy_days INTEGER NOT NULL,
    wind_speed_mean_kmh REAL NOT NULL,
    wind_speed_max_kmh REAL NOT NULL,
    calm_wind_hours INTEGER NOT NULL,
    prevailing_wind_direction TEXT NOT NULL,
    cloud_cover_mean_pct REAL NOT NULL,
    hot_hours_ge_40c INTEGER NOT NULL,
    heavy_rain_hours_ge_7_5mm INTEGER NOT NULL,
    temp_mean_rank INTEGER NOT NULL,
    total_precip_rank INTEGER NOT NULL,
    humidity_mean_rank INTEGER NOT NULL,
    wind_speed_mean_rank INTEGER NOT NULL
);

-- 2. Hourly Enriched Fact Table: 1 row per (city, time) (70,176 rows)
CREATE TABLE hourly_weather (
    city TEXT NOT NULL,
    time TEXT NOT NULL,
    date TEXT NOT NULL,
    hour INTEGER NOT NULL,
    year INTEGER NOT NULL,
    year_month TEXT NOT NULL,
    month_number INTEGER NOT NULL,
    month_name TEXT NOT NULL,
    quarter INTEGER NOT NULL,
    day INTEGER NOT NULL,
    weekday_name TEXT NOT NULL,
    is_weekend INTEGER NOT NULL, -- 0 = False, 1 = True
    season TEXT NOT NULL,
    season_order INTEGER NOT NULL,
    temperature_2m REAL NOT NULL,
    relative_humidity_2m INTEGER NOT NULL,
    dew_point_2m REAL NOT NULL,
    precipitation REAL NOT NULL,
    wind_speed_10m REAL NOT NULL,
    wind_direction_10m INTEGER NOT NULL,
    cloud_cover INTEGER NOT NULL,
    is_rainy_hour INTEGER NOT NULL, -- 0 = False, 1 = True
    rainfall_intensity TEXT NOT NULL,
    is_calm_wind INTEGER NOT NULL, -- 0 = False, 1 = True
    wind_direction_compass TEXT NOT NULL,
    humidity_category TEXT NOT NULL,
    temp_monthly_baseline_c REAL NOT NULL,
    temp_anomaly_c REAL NOT NULL,
    PRIMARY KEY (city, time),
    FOREIGN KEY (city) REFERENCES city_comparison(city)
);

-- 3. Daily City Summary Table: 1 row per (city, date) (2,924 rows)
CREATE TABLE daily_weather (
    city TEXT NOT NULL,
    date TEXT NOT NULL,
    year INTEGER NOT NULL,
    year_month TEXT NOT NULL,
    month_number INTEGER NOT NULL,
    month_name TEXT NOT NULL,
    quarter INTEGER NOT NULL,
    day INTEGER NOT NULL,
    weekday_name TEXT NOT NULL,
    is_weekend INTEGER NOT NULL, -- 0 = False, 1 = True
    season TEXT NOT NULL,
    season_order INTEGER NOT NULL,
    hours_count INTEGER NOT NULL,
    temp_mean_c REAL NOT NULL,
    temp_min_c REAL NOT NULL,
    temp_max_c REAL NOT NULL,
    temp_range_c REAL NOT NULL,
    humidity_mean_pct REAL NOT NULL,
    dew_point_mean_c REAL NOT NULL,
    total_precipitation_mm REAL NOT NULL,
    rainy_hours INTEGER NOT NULL,
    wind_speed_mean_kmh REAL NOT NULL,
    wind_speed_max_kmh REAL NOT NULL,
    cloud_cover_mean_pct REAL NOT NULL,
    temp_anomaly_mean_c REAL NOT NULL,
    PRIMARY KEY (city, date),
    FOREIGN KEY (city) REFERENCES city_comparison(city)
);

-- 4. Monthly City Summary Table: 1 row per (city, year_month) (96 rows)
CREATE TABLE monthly_weather (
    city TEXT NOT NULL,
    year INTEGER NOT NULL,
    year_month TEXT NOT NULL,
    month_number INTEGER NOT NULL,
    month_name TEXT NOT NULL,
    quarter INTEGER NOT NULL,
    season TEXT NOT NULL,
    season_order INTEGER NOT NULL,
    days_count INTEGER NOT NULL,
    hours_count INTEGER NOT NULL,
    temp_mean_c REAL NOT NULL,
    temp_min_c REAL NOT NULL,
    temp_max_c REAL NOT NULL,
    temp_range_c REAL NOT NULL,
    humidity_mean_pct REAL NOT NULL,
    dew_point_mean_c REAL NOT NULL,
    total_precipitation_mm REAL NOT NULL,
    rainy_hours INTEGER NOT NULL,
    rainy_days INTEGER NOT NULL,
    wind_speed_mean_kmh REAL NOT NULL,
    wind_speed_max_kmh REAL NOT NULL,
    cloud_cover_mean_pct REAL NOT NULL,
    temp_monthly_baseline_c REAL NOT NULL,
    temp_anomaly_mean_c REAL NOT NULL,
    PRIMARY KEY (city, year_month),
    FOREIGN KEY (city) REFERENCES city_comparison(city)
);

-- 5. Seasonal City Summary Table: 1 row per (city, season) (16 rows)
CREATE TABLE seasonal_weather (
    city TEXT NOT NULL,
    season TEXT NOT NULL,
    season_order INTEGER NOT NULL,
    days_count INTEGER NOT NULL,
    hours_count INTEGER NOT NULL,
    temp_mean_c REAL NOT NULL,
    temp_min_c REAL NOT NULL,
    temp_max_c REAL NOT NULL,
    temp_range_c REAL NOT NULL,
    temp_std_c REAL NOT NULL,
    humidity_mean_pct REAL NOT NULL,
    dew_point_mean_c REAL NOT NULL,
    total_precipitation_mm REAL NOT NULL,
    mean_annual_season_precip_mm REAL NOT NULL,
    rainy_hours INTEGER NOT NULL,
    rainy_days INTEGER NOT NULL,
    wind_speed_mean_kmh REAL NOT NULL,
    wind_speed_max_kmh REAL NOT NULL,
    calm_wind_hours INTEGER NOT NULL,
    prevailing_wind_direction TEXT NOT NULL,
    cloud_cover_mean_pct REAL NOT NULL,
    PRIMARY KEY (city, season),
    FOREIGN KEY (city) REFERENCES city_comparison(city)
);

-- 6. Extreme Weather Event Candidates: 1 row per (city, time, event_type) (2,876 rows)
CREATE TABLE extreme_weather_events (
    city TEXT NOT NULL,
    time TEXT NOT NULL,
    date TEXT NOT NULL,
    year INTEGER NOT NULL,
    month_name TEXT NOT NULL,
    season TEXT NOT NULL,
    event_type TEXT NOT NULL,
    trigger_rule TEXT NOT NULL,
    observed_value REAL NOT NULL,
    unit TEXT NOT NULL,
    city_threshold REAL NOT NULL,
    temperature_2m REAL NOT NULL,
    relative_humidity_2m INTEGER NOT NULL,
    dew_point_2m REAL NOT NULL,
    precipitation REAL NOT NULL,
    wind_speed_10m REAL NOT NULL,
    wind_direction_compass TEXT NOT NULL,
    cloud_cover INTEGER NOT NULL,
    temp_anomaly_c REAL NOT NULL,
    PRIMARY KEY (city, time, event_type),
    FOREIGN KEY (city) REFERENCES city_comparison(city)
);

-- 7. Wind Direction Distribution: 1 row per (city, wind_direction_compass) (34 rows)
-- Note: pct_of_non_calm_hours is intentionally NULL for 'Calm' rows.
CREATE TABLE wind_direction_distribution (
    city TEXT NOT NULL,
    wind_direction_compass TEXT NOT NULL,
    compass_order INTEGER NOT NULL,
    hours_count INTEGER NOT NULL,
    pct_of_all_hours REAL NOT NULL,
    pct_of_non_calm_hours REAL,
    mean_wind_speed_kmh REAL NOT NULL,
    max_wind_speed_kmh REAL NOT NULL,
    mean_temp_c REAL NOT NULL,
    mean_humidity_pct REAL NOT NULL,
    PRIMARY KEY (city, wind_direction_compass),
    FOREIGN KEY (city) REFERENCES city_comparison(city)
);

-- Helpful indexes for common analytical queries
CREATE INDEX idx_hourly_date ON hourly_weather(date);
CREATE INDEX idx_hourly_year_month ON hourly_weather(year_month);
CREATE INDEX idx_hourly_season ON hourly_weather(season);
CREATE INDEX idx_daily_year_month ON daily_weather(year_month);
CREATE INDEX idx_daily_season ON daily_weather(season);
CREATE INDEX idx_extreme_event_type ON extreme_weather_events(event_type);
