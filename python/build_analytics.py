"""Feature engineering and analytical dataset pipeline for India Urban Weather.

Reads the validated master dataset (``data/processed/india_urban_weather.csv``)
and raw JSON metadata (read-only) to produce enriched hourly data, summary
aggregations, extreme-event candidates, wind-direction distributions, and an
automated reconciliation report in ``data/processed/analytics/``.

Never modifies ``data/raw/`` or overwrites ``data/processed/india_urban_weather.csv``.
Never deletes outliers or extreme weather observations.

Run from the project root:
    .\\.venv\\Scripts\\python.exe python\\build_analytics.py
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

PYTHON_DIR = Path(__file__).resolve().parent
if str(PYTHON_DIR) not in sys.path:
    sys.path.insert(0, str(PYTHON_DIR))

from validate_data import (  # noqa: E402
    DATA_FILE,
    EXPECTED_CITIES,
    EXPECTED_END,
    EXPECTED_START,
    PROCESSED_FOLDER,
    PROJECT_DIR,
    RAW_FOLDER,
)

# ---------------------------------------------------------------------------
# Configuration & Documented Thresholds
# ---------------------------------------------------------------------------

ANALYTICS_FOLDER = PROCESSED_FOLDER / "analytics"

HOURLY_ENRICHED_FILE = ANALYTICS_FOLDER / "weather_hourly_enriched.csv"
DAILY_SUMMARY_FILE = ANALYTICS_FOLDER / "weather_daily_city_summary.csv"
MONTHLY_SUMMARY_FILE = ANALYTICS_FOLDER / "weather_monthly_city_summary.csv"
SEASONAL_SUMMARY_FILE = ANALYTICS_FOLDER / "weather_seasonal_city_summary.csv"
CITY_COMPARISON_FILE = ANALYTICS_FOLDER / "weather_city_comparison_summary.csv"
EXTREME_EVENTS_FILE = ANALYTICS_FOLDER / "extreme_weather_event_candidates.csv"
WIND_DISTRIBUTION_FILE = ANALYTICS_FOLDER / "wind_direction_distribution.csv"
ANALYTICS_VALIDATION_CSV = ANALYTICS_FOLDER / "analytics_validation_report.csv"
ANALYTICS_VALIDATION_JSON = ANALYTICS_FOLDER / "analytics_validation_report.json"

# Indian meteorological seasons (IMD convention)
MONTH_TO_SEASON: dict[int, str] = {
    12: "Winter",
    1: "Winter",
    2: "Winter",
    3: "Pre-monsoon",
    4: "Pre-monsoon",
    5: "Pre-monsoon",
    6: "Monsoon",
    7: "Monsoon",
    8: "Monsoon",
    9: "Monsoon",
    10: "Post-monsoon",
    11: "Post-monsoon",
}

SEASON_ORDER: dict[str, int] = {
    "Winter": 1,
    "Pre-monsoon": 2,
    "Monsoon": 3,
    "Post-monsoon": 4,
}

# Hourly rainfall intensity thresholds (mm/hr), adapted for hourly ERA5 data
# (distinct from IMD's 24-hour daily rainfall classification).
RAINFALL_BINS_MM = (-np.inf, 0.0, 0.5, 2.5, 7.5, np.inf)
RAINFALL_LABELS = (
    "No Rain",
    "Trace / Drizzle",
    "Light",
    "Moderate",
    "Heavy",
)
# Right-inclusive=False except we handle == 0.0 explicitly in classify_rainfall_intensity.

# 8-point compass sectors (45° each, centered on cardinal/intercardinal bearings)
COMPASS_SECTORS = ("N", "NE", "E", "SE", "S", "SW", "W", "NW")
COMPASS_ORDER: dict[str, int] = {
    "N": 1,
    "NE": 2,
    "E": 3,
    "SE": 4,
    "S": 5,
    "SW": 6,
    "W": 7,
    "NW": 8,
    "Calm": 9,
}

# Relative humidity bands (%) aligned with common meteorological / comfort ranges
HUMIDITY_BINS_PCT = (-np.inf, 30.0, 50.0, 70.0, 85.0, np.inf)
HUMIDITY_LABELS = ("Very Dry", "Dry", "Moderate", "Humid", "Very Humid")

# Extreme weather event candidate thresholds (all retained, flagged for study)
EXTREME_HEAT_ABS_C = 40.0
EXTREME_RAIN_ABS_MM_HR = 7.5
RAPID_TEMP_JUMP_C = 8.0
RAPID_HUMIDITY_JUMP_PCT = 30.0
RAPID_WIND_JUMP_KMH = 20.0

YEARS_IN_PERIOD = 2  # 2024 and 2025


# ---------------------------------------------------------------------------
# Feature Engineering Functions
# ---------------------------------------------------------------------------


def load_city_metadata() -> dict[str, dict[str, Any]]:
    """Read grid coordinate and elevation metadata from raw JSON files (read-only)."""
    meta: dict[str, dict[str, Any]] = {}
    for city in EXPECTED_CITIES:
        json_path = RAW_FOLDER / f"{city.lower()}_weather.json"
        if json_path.exists():
            with open(json_path, "r", encoding="utf-8") as f:
                payload = json.load(f)
            meta[city] = {
                "grid_latitude": payload.get("latitude"),
                "grid_longitude": payload.get("longitude"),
                "elevation_m": payload.get("elevation"),
            }
        else:
            meta[city] = {
                "grid_latitude": np.nan,
                "grid_longitude": np.nan,
                "elevation_m": np.nan,
            }
    return meta


def classify_rainfall_intensity(precipitation_mm: pd.Series) -> pd.Series:
    """Classify hourly precipitation (mm/hr) into intensity categories.

    Thresholds:
    - ``0.0`` mm/hr: ``No Rain``
    - ``(0.0, 0.5)`` mm/hr: ``Trace / Drizzle``
    - ``[0.5, 2.5)`` mm/hr: ``Light``
    - ``[2.5, 7.5)`` mm/hr: ``Moderate``
    - ``>= 7.5`` mm/hr: ``Heavy``
    """
    p = precipitation_mm.astype(float)
    conditions = [
        p == 0.0,
        (p > 0.0) & (p < 0.5),
        (p >= 0.5) & (p < 2.5),
        (p >= 2.5) & (p < 7.5),
        p >= 7.5,
    ]
    return pd.Series(
        np.select(conditions, RAINFALL_LABELS, default="Unknown"),
        index=precipitation_mm.index,
        dtype="str",
    )


def classify_wind_direction(
    wind_direction_deg: pd.Series,
    wind_speed_kmh: pd.Series,
) -> pd.Series:
    """Map wind direction degrees to 8-point compass sectors, honoring calm winds.

    When ``wind_speed_10m == 0``, direction is physically undefined/nominal and is
    labeled ``"Calm"``. For positive wind speeds, angles are normalized modulo 360°
    so both ``0°`` and ``360°`` map to ``"N"``.
    """
    angle = wind_direction_deg.astype(float) % 360.0
    # Shift by +22.5° so sector 0 covers [337.5, 360) U [0, 22.5) -> "N"
    sector_idx = (((angle + 22.5) // 45.0).astype(int)) % 8
    compass = np.array(COMPASS_SECTORS, dtype=object)[sector_idx]
    is_calm = wind_speed_kmh.astype(float) == 0.0
    result = np.where(is_calm, "Calm", compass)
    return pd.Series(result, index=wind_direction_deg.index, dtype="str")


def classify_humidity(relative_humidity_pct: pd.Series) -> pd.Series:
    """Classify relative humidity (%) into atmospheric/comfort categories.

    Thresholds:
    - ``< 30%``: ``Very Dry``
    - ``[30%, 50%)``: ``Dry``
    - ``[50%, 70%)``: ``Moderate``
    - ``[70%, 85%)``: ``Humid``
    - ``>= 85%``: ``Very Humid``
    """
    rh = relative_humidity_pct.astype(float)
    conditions = [
        rh < 30.0,
        (rh >= 30.0) & (rh < 50.0),
        (rh >= 50.0) & (rh < 70.0),
        (rh >= 70.0) & (rh < 85.0),
        rh >= 85.0,
    ]
    return pd.Series(
        np.select(conditions, HUMIDITY_LABELS, default="Unknown"),
        index=relative_humidity_pct.index,
        dtype="str",
    )


def add_date_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add calendar and Indian meteorological season columns from ``time``."""
    out = df.copy()
    ts = pd.to_datetime(out["time"], format="%Y-%m-%dT%H:%M", errors="raise")

    out["time_dt"] = ts
    out["date"] = ts.dt.strftime("%Y-%m-%d")
    out["hour"] = ts.dt.hour.astype(int)
    out["year"] = ts.dt.year.astype(int)
    out["year_month"] = ts.dt.strftime("%Y-%m")
    out["month_number"] = ts.dt.month.astype(int)
    out["month_name"] = ts.dt.month_name()
    out["quarter"] = ts.dt.quarter.astype(int)
    out["day"] = ts.dt.day.astype(int)
    out["weekday_name"] = ts.dt.day_name()
    out["is_weekend"] = (ts.dt.day_of_week >= 5)
    out["season"] = out["month_number"].map(MONTH_TO_SEASON)
    out["season_order"] = out["season"].map(SEASON_ORDER).astype(int)
    return out


def add_weather_features(df: pd.DataFrame) -> pd.DataFrame:
    """Add meteorological categories and city-month temperature anomaly features."""
    out = df.copy()

    out["is_rainy_hour"] = out["precipitation"] > 0.0
    out["rainfall_intensity"] = classify_rainfall_intensity(out["precipitation"])
    out["is_calm_wind"] = out["wind_speed_10m"] == 0.0
    out["wind_direction_compass"] = classify_wind_direction(
        out["wind_direction_10m"],
        out["wind_speed_10m"],
    )
    out["humidity_category"] = classify_humidity(out["relative_humidity_2m"])

    # 2-year (2024–2025) intra-dataset monthly baseline per city
    baseline = out.groupby(["city", "month_number"])["temperature_2m"].transform("mean")
    out["temp_monthly_baseline_c"] = baseline
    out["temp_anomaly_c"] = out["temperature_2m"] - out["temp_monthly_baseline_c"]
    return out


def enrich_hourly_data(raw_master_df: pd.DataFrame) -> pd.DataFrame:
    """Sort master data deterministically and attach date and weather features."""
    df = raw_master_df.copy()
    df = add_date_features(df)
    df = df.sort_values(["city", "time_dt"], kind="mergesort").reset_index(drop=True)
    df = add_weather_features(df)

    # Keep canonical ISO string timestamp for CSV exports and drop helper datetime
    ordered_cols = [
        "city",
        "time",
        "date",
        "hour",
        "year",
        "year_month",
        "month_number",
        "month_name",
        "quarter",
        "day",
        "weekday_name",
        "is_weekend",
        "season",
        "season_order",
        "temperature_2m",
        "relative_humidity_2m",
        "dew_point_2m",
        "precipitation",
        "wind_speed_10m",
        "wind_direction_10m",
        "cloud_cover",
        "is_rainy_hour",
        "rainfall_intensity",
        "is_calm_wind",
        "wind_direction_compass",
        "humidity_category",
        "temp_monthly_baseline_c",
        "temp_anomaly_c",
    ]
    return df[ordered_cols]


# ---------------------------------------------------------------------------
# Analytical Aggregations
# ---------------------------------------------------------------------------


def prevailing_non_calm_wind(series: pd.Series) -> str:
    """Return the most frequent compass direction excluding ``'Calm'``."""
    non_calm = series[series != "Calm"]
    if non_calm.empty:
        return "Calm"
    counts = non_calm.value_counts()
    # Deterministic tie-breaker using compass order
    top_count = counts.max()
    tied = sorted(counts[counts == top_count].index.tolist(), key=lambda d: COMPASS_ORDER.get(d, 99))
    return tied[0]


def build_daily_summary(hourly_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate hourly data to daily city summaries (precipitation is SUMMED)."""
    group_cols = [
        "city",
        "date",
        "year",
        "year_month",
        "month_number",
        "month_name",
        "quarter",
        "day",
        "weekday_name",
        "is_weekend",
        "season",
        "season_order",
    ]
    daily = (
        hourly_df.groupby(group_cols, as_index=False, sort=True)
        .agg(
            hours_count=("time", "size"),
            temp_mean_c=("temperature_2m", "mean"),
            temp_min_c=("temperature_2m", "min"),
            temp_max_c=("temperature_2m", "max"),
            humidity_mean_pct=("relative_humidity_2m", "mean"),
            dew_point_mean_c=("dew_point_2m", "mean"),
            total_precipitation_mm=("precipitation", "sum"),
            rainy_hours=("is_rainy_hour", "sum"),
            wind_speed_mean_kmh=("wind_speed_10m", "mean"),
            wind_speed_max_kmh=("wind_speed_10m", "max"),
            cloud_cover_mean_pct=("cloud_cover", "mean"),
            temp_anomaly_mean_c=("temp_anomaly_c", "mean"),
        )
    )
    daily["temp_range_c"] = daily["temp_max_c"] - daily["temp_min_c"]
    daily = daily.sort_values(["city", "date"], kind="mergesort").reset_index(drop=True)

    ordered = [
        *group_cols,
        "hours_count",
        "temp_mean_c",
        "temp_min_c",
        "temp_max_c",
        "temp_range_c",
        "humidity_mean_pct",
        "dew_point_mean_c",
        "total_precipitation_mm",
        "rainy_hours",
        "wind_speed_mean_kmh",
        "wind_speed_max_kmh",
        "cloud_cover_mean_pct",
        "temp_anomaly_mean_c",
    ]
    return daily[ordered]


def build_monthly_summary(hourly_df: pd.DataFrame, daily_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate hourly data to monthly city summaries (precipitation is SUMMED)."""
    group_cols = [
        "city",
        "year",
        "year_month",
        "month_number",
        "month_name",
        "quarter",
        "season",
        "season_order",
    ]
    monthly = (
        hourly_df.groupby(group_cols, as_index=False, sort=True)
        .agg(
            hours_count=("time", "size"),
            temp_mean_c=("temperature_2m", "mean"),
            temp_min_c=("temperature_2m", "min"),
            temp_max_c=("temperature_2m", "max"),
            humidity_mean_pct=("relative_humidity_2m", "mean"),
            dew_point_mean_c=("dew_point_2m", "mean"),
            total_precipitation_mm=("precipitation", "sum"),
            rainy_hours=("is_rainy_hour", "sum"),
            wind_speed_mean_kmh=("wind_speed_10m", "mean"),
            wind_speed_max_kmh=("wind_speed_10m", "max"),
            cloud_cover_mean_pct=("cloud_cover", "mean"),
            temp_monthly_baseline_c=("temp_monthly_baseline_c", "first"),
            temp_anomaly_mean_c=("temp_anomaly_c", "mean"),
        )
    )

    daily_stats = (
        daily_df.groupby(["city", "year_month"], as_index=False)
        .agg(
            days_count=("date", "size"),
            rainy_days=("total_precipitation_mm", lambda s: int((s > 0.0).sum())),
        )
    )
    monthly = monthly.merge(daily_stats, on=["city", "year_month"], how="left")
    monthly["temp_range_c"] = monthly["temp_max_c"] - monthly["temp_min_c"]
    monthly = monthly.sort_values(["city", "year_month"], kind="mergesort").reset_index(drop=True)

    ordered = [
        *group_cols,
        "days_count",
        "hours_count",
        "temp_mean_c",
        "temp_min_c",
        "temp_max_c",
        "temp_range_c",
        "humidity_mean_pct",
        "dew_point_mean_c",
        "total_precipitation_mm",
        "rainy_hours",
        "rainy_days",
        "wind_speed_mean_kmh",
        "wind_speed_max_kmh",
        "cloud_cover_mean_pct",
        "temp_monthly_baseline_c",
        "temp_anomaly_mean_c",
    ]
    return monthly[ordered]


def build_seasonal_summary(hourly_df: pd.DataFrame, daily_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate 2024–2025 data by city and Indian meteorological season."""
    seasonal = (
        hourly_df.groupby(["city", "season", "season_order"], as_index=False)
        .agg(
            hours_count=("time", "size"),
            temp_mean_c=("temperature_2m", "mean"),
            temp_min_c=("temperature_2m", "min"),
            temp_max_c=("temperature_2m", "max"),
            temp_std_c=("temperature_2m", "std"),
            humidity_mean_pct=("relative_humidity_2m", "mean"),
            dew_point_mean_c=("dew_point_2m", "mean"),
            total_precipitation_mm=("precipitation", "sum"),
            rainy_hours=("is_rainy_hour", "sum"),
            wind_speed_mean_kmh=("wind_speed_10m", "mean"),
            wind_speed_max_kmh=("wind_speed_10m", "max"),
            calm_wind_hours=("is_calm_wind", "sum"),
            prevailing_wind_direction=("wind_direction_compass", prevailing_non_calm_wind),
            cloud_cover_mean_pct=("cloud_cover", "mean"),
        )
    )

    daily_stats = (
        daily_df.groupby(["city", "season"], as_index=False)
        .agg(
            days_count=("date", "size"),
            rainy_days=("total_precipitation_mm", lambda s: int((s > 0.0).sum())),
        )
    )
    seasonal = seasonal.merge(daily_stats, on=["city", "season"], how="left")
    seasonal["mean_annual_season_precip_mm"] = seasonal["total_precipitation_mm"] / YEARS_IN_PERIOD
    seasonal["temp_range_c"] = seasonal["temp_max_c"] - seasonal["temp_min_c"]
    seasonal = seasonal.sort_values(["city", "season_order"], kind="mergesort").reset_index(drop=True)

    ordered = [
        "city",
        "season",
        "season_order",
        "days_count",
        "hours_count",
        "temp_mean_c",
        "temp_min_c",
        "temp_max_c",
        "temp_range_c",
        "temp_std_c",
        "humidity_mean_pct",
        "dew_point_mean_c",
        "total_precipitation_mm",
        "mean_annual_season_precip_mm",
        "rainy_hours",
        "rainy_days",
        "wind_speed_mean_kmh",
        "wind_speed_max_kmh",
        "calm_wind_hours",
        "prevailing_wind_direction",
        "cloud_cover_mean_pct",
    ]
    return seasonal[ordered]


def build_city_comparison_summary(
    hourly_df: pd.DataFrame,
    daily_df: pd.DataFrame,
    city_meta: dict[str, dict[str, Any]],
) -> pd.DataFrame:
    """Create a 4-row overall comparison profile across target cities."""
    summary = (
        hourly_df.groupby("city", as_index=False, sort=True)
        .agg(
            hours_count=("time", "size"),
            temp_mean_c=("temperature_2m", "mean"),
            temp_min_c=("temperature_2m", "min"),
            temp_max_c=("temperature_2m", "max"),
            temp_std_c=("temperature_2m", "std"),
            humidity_mean_pct=("relative_humidity_2m", "mean"),
            dew_point_mean_c=("dew_point_2m", "mean"),
            total_precipitation_mm=("precipitation", "sum"),
            rainy_hours=("is_rainy_hour", "sum"),
            wind_speed_mean_kmh=("wind_speed_10m", "mean"),
            wind_speed_max_kmh=("wind_speed_10m", "max"),
            calm_wind_hours=("is_calm_wind", "sum"),
            prevailing_wind_direction=("wind_direction_compass", prevailing_non_calm_wind),
            cloud_cover_mean_pct=("cloud_cover", "mean"),
            hot_hours_ge_40c=("temperature_2m", lambda s: int((s >= EXTREME_HEAT_ABS_C).sum())),
            heavy_rain_hours_ge_7_5mm=("precipitation", lambda s: int((s >= EXTREME_RAIN_ABS_MM_HR).sum())),
        )
    )

    daily_stats = (
        daily_df.groupby("city", as_index=False)
        .agg(
            days_count=("date", "size"),
            rainy_days=("total_precipitation_mm", lambda s: int((s > 0.0).sum())),
        )
    )
    summary = summary.merge(daily_stats, on="city", how="left")

    summary["grid_latitude"] = summary["city"].map(lambda c: city_meta.get(c, {}).get("grid_latitude"))
    summary["grid_longitude"] = summary["city"].map(lambda c: city_meta.get(c, {}).get("grid_longitude"))
    summary["elevation_m"] = summary["city"].map(lambda c: city_meta.get(c, {}).get("elevation_m"))
    summary["temp_range_c"] = summary["temp_max_c"] - summary["temp_min_c"]
    summary["mean_annual_precip_mm"] = summary["total_precipitation_mm"] / YEARS_IN_PERIOD
    summary["rainy_hours_pct"] = (summary["rainy_hours"] / summary["hours_count"]) * 100.0

    # Ranks (1 = highest)
    summary["temp_mean_rank"] = summary["temp_mean_c"].rank(ascending=False, method="min").astype(int)
    summary["total_precip_rank"] = summary["total_precipitation_mm"].rank(ascending=False, method="min").astype(int)
    summary["humidity_mean_rank"] = summary["humidity_mean_pct"].rank(ascending=False, method="min").astype(int)
    summary["wind_speed_mean_rank"] = summary["wind_speed_mean_kmh"].rank(ascending=False, method="min").astype(int)

    summary = summary.sort_values("temp_mean_rank", kind="mergesort").reset_index(drop=True)

    ordered = [
        "city",
        "grid_latitude",
        "grid_longitude",
        "elevation_m",
        "hours_count",
        "days_count",
        "temp_mean_c",
        "temp_min_c",
        "temp_max_c",
        "temp_range_c",
        "temp_std_c",
        "humidity_mean_pct",
        "dew_point_mean_c",
        "total_precipitation_mm",
        "mean_annual_precip_mm",
        "rainy_hours",
        "rainy_hours_pct",
        "rainy_days",
        "wind_speed_mean_kmh",
        "wind_speed_max_kmh",
        "calm_wind_hours",
        "prevailing_wind_direction",
        "cloud_cover_mean_pct",
        "hot_hours_ge_40c",
        "heavy_rain_hours_ge_7_5mm",
        "temp_mean_rank",
        "total_precip_rank",
        "humidity_mean_rank",
        "wind_speed_mean_rank",
    ]
    return summary[ordered]


def build_extreme_weather_candidates(hourly_df: pd.DataFrame) -> pd.DataFrame:
    """Identify candidate extreme weather hours without deleting anything from source data.

    Combines transparent absolute thresholds, per-city 1st/99th percentile
    thresholds, and rapid 1-hour step changes.
    """
    base_cols = [
        "city",
        "time",
        "date",
        "year",
        "month_name",
        "season",
        "temperature_2m",
        "relative_humidity_2m",
        "dew_point_2m",
        "precipitation",
        "wind_speed_10m",
        "wind_direction_compass",
        "cloud_cover",
        "temp_anomaly_c",
    ]
    df = hourly_df.sort_values(["city", "time"], kind="mergesort").reset_index(drop=True)
    chunks: list[pd.DataFrame] = []

    def add_events(
        mask: pd.Series,
        event_type: str,
        trigger_rule: str,
        observed: pd.Series,
        unit: str,
        threshold: pd.Series | float,
    ) -> None:
        idx = mask.fillna(False)
        if not idx.any():
            return
        sub = df.loc[idx, base_cols].copy()
        sub.insert(6, "event_type", event_type)
        sub.insert(7, "trigger_rule", trigger_rule)
        sub.insert(8, "observed_value", observed.loc[idx].round(2).values)
        sub.insert(9, "unit", unit)
        if isinstance(threshold, pd.Series):
            sub.insert(10, "city_threshold", threshold.loc[idx].round(2).values)
        else:
            sub.insert(10, "city_threshold", round(float(threshold), 2))
        chunks.append(sub)

    # 1. Domain absolute thresholds
    add_events(
        df["temperature_2m"] >= EXTREME_HEAT_ABS_C,
        "Extreme Heat (Absolute)",
        f"temperature_2m >= {EXTREME_HEAT_ABS_C}°C",
        df["temperature_2m"],
        "°C",
        EXTREME_HEAT_ABS_C,
    )
    add_events(
        df["precipitation"] >= EXTREME_RAIN_ABS_MM_HR,
        "Heavy Hourly Rain (Absolute)",
        f"precipitation >= {EXTREME_RAIN_ABS_MM_HR} mm/hr",
        df["precipitation"],
        "mm/hr",
        EXTREME_RAIN_ABS_MM_HR,
    )

    # 2. Per-city percentile extremes (captures locally unusual weather per climate)
    temp_p99 = df.groupby("city")["temperature_2m"].transform(lambda s: s.quantile(0.99))
    temp_p01 = df.groupby("city")["temperature_2m"].transform(lambda s: s.quantile(0.01))
    wind_p99 = df.groupby("city")["wind_speed_10m"].transform(lambda s: s.quantile(0.99))

    add_events(
        df["temperature_2m"] >= temp_p99,
        "Local Heat Extreme (City P99)",
        "temperature_2m >= city 99th percentile",
        df["temperature_2m"],
        "°C",
        temp_p99,
    )
    add_events(
        df["temperature_2m"] <= temp_p01,
        "Local Cold Extreme (City P01)",
        "temperature_2m <= city 1st percentile",
        df["temperature_2m"],
        "°C",
        temp_p01,
    )
    add_events(
        df["wind_speed_10m"] >= wind_p99,
        "High Wind Extreme (City P99)",
        "wind_speed_10m >= city 99th percentile",
        df["wind_speed_10m"],
        "km/h",
        wind_p99,
    )

    # Rainy-hour 99th percentile per city (avoids Q=0 distortion from dry hours)
    rain_p99_map = (
        df.loc[df["precipitation"] > 0.0]
        .groupby("city")["precipitation"]
        .quantile(0.99)
        .to_dict()
    )
    rain_p99 = df["city"].map(rain_p99_map)
    add_events(
        (df["precipitation"] > 0.0) & rain_p99.notna() & (df["precipitation"] >= rain_p99),
        "Local Rain Extreme (City Rainy-Hr P99)",
        "precipitation >= city 99th percentile of rainy hours",
        df["precipitation"],
        "mm/hr",
        rain_p99,
    )

    # 3. Rapid 1-hour transitions
    temp_diff = df.groupby("city")["temperature_2m"].diff()
    rh_diff = df.groupby("city")["relative_humidity_2m"].diff()
    wind_diff = df.groupby("city")["wind_speed_10m"].diff()

    add_events(
        temp_diff.abs() >= RAPID_TEMP_JUMP_C,
        "Rapid Temperature Shift",
        f"|delta_1h temperature_2m| >= {RAPID_TEMP_JUMP_C}°C",
        temp_diff,
        "°C/hr",
        RAPID_TEMP_JUMP_C,
    )
    add_events(
        rh_diff.abs() >= RAPID_HUMIDITY_JUMP_PCT,
        "Rapid Humidity Shift",
        f"|delta_1h relative_humidity_2m| >= {RAPID_HUMIDITY_JUMP_PCT}%",
        rh_diff,
        "%/hr",
        RAPID_HUMIDITY_JUMP_PCT,
    )
    add_events(
        wind_diff.abs() >= RAPID_WIND_JUMP_KMH,
        "Rapid Wind Speed Shift",
        f"|delta_1h wind_speed_10m| >= {RAPID_WIND_JUMP_KMH} km/h",
        wind_diff,
        "km/h/hr",
        RAPID_WIND_JUMP_KMH,
    )

    if not chunks:
        return pd.DataFrame(
            columns=[
                *base_cols[:6],
                "event_type",
                "trigger_rule",
                "observed_value",
                "unit",
                "city_threshold",
                *base_cols[6:],
            ]
        )

    events = pd.concat(chunks, ignore_index=True)
    events = events.sort_values(["event_type", "city", "time"], kind="mergesort").reset_index(drop=True)
    return events


def build_wind_direction_distribution(hourly_df: pd.DataFrame) -> pd.DataFrame:
    """Compute wind direction frequencies per city, separating ``Calm`` hours."""
    dist = (
        hourly_df.groupby(["city", "wind_direction_compass"], as_index=False)
        .agg(
            hours_count=("time", "size"),
            mean_wind_speed_kmh=("wind_speed_10m", "mean"),
            max_wind_speed_kmh=("wind_speed_10m", "max"),
            mean_temp_c=("temperature_2m", "mean"),
            mean_humidity_pct=("relative_humidity_2m", "mean"),
        )
    )
    dist["compass_order"] = dist["wind_direction_compass"].map(COMPASS_ORDER).astype(int)

    total_by_city = dist.groupby("city")["hours_count"].transform("sum")
    non_calm_by_city = (
        dist.loc[dist["wind_direction_compass"] != "Calm"]
        .groupby("city")["hours_count"]
        .sum()
    )
    dist["pct_of_all_hours"] = (dist["hours_count"] / total_by_city) * 100.0
    dist["pct_of_non_calm_hours"] = np.where(
        dist["wind_direction_compass"] == "Calm",
        np.nan,
        (dist["hours_count"] / dist["city"].map(non_calm_by_city)) * 100.0,
    )

    dist = dist.sort_values(["city", "compass_order"], kind="mergesort").reset_index(drop=True)

    ordered = [
        "city",
        "wind_direction_compass",
        "compass_order",
        "hours_count",
        "pct_of_all_hours",
        "pct_of_non_calm_hours",
        "mean_wind_speed_kmh",
        "max_wind_speed_kmh",
        "mean_temp_c",
        "mean_humidity_pct",
    ]
    return dist[ordered]


# ---------------------------------------------------------------------------
# Analytics Validation & Reconciliation
# ---------------------------------------------------------------------------


def validate_analytical_outputs(
    source_df: pd.DataFrame,
    hourly_df: pd.DataFrame,
    daily_df: pd.DataFrame,
    monthly_df: pd.DataFrame,
    seasonal_df: pd.DataFrame,
    city_df: pd.DataFrame,
    extreme_df: pd.DataFrame,
    wind_dist_df: pd.DataFrame,
    expect_full_calendar: bool = True,
) -> pd.DataFrame:
    """Validate coverage, uniqueness, nulls, formulas, and precipitation reconciliation."""
    checks: list[dict[str, Any]] = []

    def add_check(name: str, passed: bool, detail: str) -> None:
        checks.append(
            {
                "check": name,
                "status": "PASS" if passed else "FAIL",
                "detail": detail,
            }
        )

    expected_set = set(EXPECTED_CITIES)

    # 1. City coverage across every analytical output
    tables_for_city_check = {
        "hourly_enriched": hourly_df,
        "daily_summary": daily_df,
        "monthly_summary": monthly_df,
        "seasonal_summary": seasonal_df,
        "city_comparison": city_df,
        "wind_distribution": wind_dist_df,
    }
    bad_city_tables = [
        name for name, t in tables_for_city_check.items() if set(t["city"].unique()) != expected_set
    ]
    add_check(
        "City coverage across all outputs",
        len(bad_city_tables) == 0,
        "All 4 target cities present in every table" if not bad_city_tables else f"Mismatch in: {bad_city_tables}",
    )

    # 2. Expected date & row coverage
    if expect_full_calendar:
        expected_hours = len(pd.date_range(EXPECTED_START, EXPECTED_END, freq="h"))
        expected_days = len(pd.date_range(EXPECTED_START, EXPECTED_END, freq="D"))
        n_cities = len(EXPECTED_CITIES)
        add_check(
            "Hourly enriched row count",
            len(hourly_df) == expected_hours * n_cities,
            f"Observed {len(hourly_df):,} vs expected {expected_hours * n_cities:,}",
        )
        add_check(
            "Daily summary row count",
            len(daily_df) == expected_days * n_cities,
            f"Observed {len(daily_df):,} vs expected {expected_days * n_cities:,}",
        )
        add_check(
            "Monthly summary row count",
            len(monthly_df) == 24 * n_cities,
            f"Observed {len(monthly_df):,} vs expected {24 * n_cities:,}",
        )
        add_check(
            "Seasonal summary row count",
            len(seasonal_df) == 4 * n_cities,
            f"Observed {len(seasonal_df):,} vs expected {4 * n_cities:,}",
        )
        add_check(
            "City comparison row count",
            len(city_df) == n_cities,
            f"Observed {len(city_df):,} vs expected {n_cities:,}",
        )
        min_date, max_date = daily_df["date"].min(), daily_df["date"].max()
        add_check(
            "Expected date range covered",
            min_date == EXPECTED_START.strftime("%Y-%m-%d") and max_date == EXPECTED_END.strftime("%Y-%m-%d"),
            f"Observed {min_date} to {max_date}",
        )

    # 3. Source row preservation (no rows dropped or outliers deleted)
    add_check(
        "Source hourly row count preserved",
        len(hourly_df) == len(source_df),
        f"Enriched={len(hourly_df):,}, Source={len(source_df):,}",
    )

    # 4. Duplicate aggregation keys
    dup_checks = {
        "hourly (city, time)": int(hourly_df.duplicated(["city", "time"]).sum()),
        "daily (city, date)": int(daily_df.duplicated(["city", "date"]).sum()),
        "monthly (city, year_month)": int(monthly_df.duplicated(["city", "year_month"]).sum()),
        "seasonal (city, season)": int(seasonal_df.duplicated(["city", "season"]).sum()),
        "city_comparison (city)": int(city_df.duplicated(["city"]).sum()),
        "wind_dist (city, compass)": int(wind_dist_df.duplicated(["city", "wind_direction_compass"]).sum()),
        "extreme_events (city, time, event_type)": int(
            extreme_df.duplicated(["city", "time", "event_type"]).sum()
        )
        if not extreme_df.empty
        else 0,
    }
    dup_issues = {k: v for k, v in dup_checks.items() if v > 0}
    add_check(
        "No duplicate aggregation keys",
        len(dup_issues) == 0,
        "Zero duplicates in all 7 datasets" if not dup_issues else f"Duplicates found: {dup_issues}",
    )

    # 5. Missing values check (pct_of_non_calm_hours is intentionally NaN only for Calm rows)
    null_issues: dict[str, int] = {}
    for name, table in (
        ("hourly_enriched", hourly_df),
        ("daily_summary", daily_df),
        ("monthly_summary", monthly_df),
        ("seasonal_summary", seasonal_df),
        ("city_comparison", city_df),
        ("extreme_events", extreme_df),
    ):
        n_null = int(table.isna().sum().sum())
        if n_null > 0:
            null_issues[name] = n_null

    wind_non_calm_nulls = int(
        wind_dist_df.drop(columns=["pct_of_non_calm_hours"]).isna().sum().sum()
        + wind_dist_df.loc[wind_dist_df["wind_direction_compass"] != "Calm", "pct_of_non_calm_hours"]
        .isna()
        .sum()
    )
    if wind_non_calm_nulls > 0:
        null_issues["wind_distribution"] = wind_non_calm_nulls

    add_check(
        "No unexpected missing values",
        len(null_issues) == 0,
        "Zero unexpected nulls (pct_of_non_calm_hours is NaN only for Calm)" if not null_issues else f"Nulls: {null_issues}",
    )

    # 6. Seasonal classification verification
    expected_seasons = hourly_df["month_number"].map(MONTH_TO_SEASON)
    bad_seasons = int((hourly_df["season"] != expected_seasons).sum())
    add_check(
        "Seasonal classification matches IMD mapping",
        bad_seasons == 0,
        f"Mismatched rows: {bad_seasons}",
    )

    # 7. Precipitation SUM reconciliation against hourly source
    hourly_precip = source_df.groupby("city")["precipitation"].sum().sort_index()
    for label, table in (
        ("Daily", daily_df),
        ("Monthly", monthly_df),
        ("Seasonal", seasonal_df),
        ("City comparison", city_df),
    ):
        agg_precip = table.groupby("city")["total_precipitation_mm"].sum().sort_index()
        max_diff = float((hourly_precip - agg_precip).abs().max())
        add_check(
            f"{label} precipitation SUM reconciles with hourly source",
            max_diff < 1e-6,
            f"Max city absolute difference: {max_diff:.8f} mm",
        )

    # 8. Wind direction classification & distribution checks
    calm_rows = hourly_df[hourly_df["wind_speed_10m"] == 0.0]
    calm_mismatches = int((calm_rows["wind_direction_compass"] != "Calm").sum())
    non_calm_rows = hourly_df[hourly_df["wind_speed_10m"] > 0.0]
    invalid_sectors = int((~non_calm_rows["wind_direction_compass"].isin(COMPASS_SECTORS)).sum())
    north_360 = non_calm_rows[non_calm_rows["wind_direction_10m"] == 360]
    north_360_bad = int((north_360["wind_direction_compass"] != "N").sum())

    add_check(
        "Calm winds labeled 'Calm' (direction ignored)",
        calm_mismatches == 0,
        f"Calm hours={len(calm_rows)}, mismatches={calm_mismatches}",
    )
    add_check(
        "Non-calm wind directions valid compass sectors (360° -> N)",
        invalid_sectors == 0 and north_360_bad == 0,
        f"Invalid sectors={invalid_sectors}, 360° not N={north_360_bad}",
    )

    wind_non_calm_pct_sum = (
        wind_dist_df.loc[wind_dist_df["wind_direction_compass"] != "Calm"]
        .groupby("city")["pct_of_non_calm_hours"]
        .sum()
    )
    max_pct_err = float((wind_non_calm_pct_sum - 100.0).abs().max())
    add_check(
        "Wind non-calm distribution sums to 100% per city",
        max_pct_err < 1e-6,
        f"Max city deviation from 100%: {max_pct_err:.8f}%",
    )

    # 9. Temperature anomaly formula & zero-mean property
    formula_err = float(
        (
            hourly_df["temp_anomaly_c"]
            - (hourly_df["temperature_2m"] - hourly_df["temp_monthly_baseline_c"])
        )
        .abs()
        .max()
    )
    group_mean_err = float(
        hourly_df.groupby(["city", "month_number"])["temp_anomaly_c"].mean().abs().max()
    )
    add_check(
        "Temperature anomaly equals T - city_month_baseline",
        formula_err < 1e-6 and group_mean_err < 1e-6,
        f"Max formula error={formula_err:.2e}°C, max group-mean error={group_mean_err:.2e}°C",
    )

    return pd.DataFrame(checks)


# ---------------------------------------------------------------------------
# Rounding helper (applied ONLY on export, never before reconciliation!)
# ---------------------------------------------------------------------------


def round_for_export(df: pd.DataFrame, decimals: int = 2) -> pd.DataFrame:
    """Round floating-point columns cleanly for readable CSV exports."""
    out = df.copy()
    for col in out.columns:
        if pd.api.types.is_float_dtype(out[col]):
            out[col] = out[col].round(decimals)
    return out


# ---------------------------------------------------------------------------
# Pipeline Entry Point
# ---------------------------------------------------------------------------


def run_analytics_pipeline(
    data_file: Path = DATA_FILE,
    save_outputs: bool = True,
    expect_full_calendar: bool = True,
) -> dict[str, Any]:
    """Run the full feature engineering and analytical dataset pipeline."""
    if not data_file.exists():
        raise FileNotFoundError(f"Master dataset not found: {data_file}")

    source_df = pd.read_csv(data_file)
    city_meta = load_city_metadata()

    hourly_df = enrich_hourly_data(source_df)
    daily_df = build_daily_summary(hourly_df)
    monthly_df = build_monthly_summary(hourly_df, daily_df)
    seasonal_df = build_seasonal_summary(hourly_df, daily_df)
    city_df = build_city_comparison_summary(hourly_df, daily_df, city_meta)
    extreme_df = build_extreme_weather_candidates(hourly_df)
    wind_dist_df = build_wind_direction_distribution(hourly_df)

    # Validate using full unrounded precision!
    validation_df = validate_analytical_outputs(
        source_df=source_df,
        hourly_df=hourly_df,
        daily_df=daily_df,
        monthly_df=monthly_df,
        seasonal_df=seasonal_df,
        city_df=city_df,
        extreme_df=extreme_df,
        wind_dist_df=wind_dist_df,
        expect_full_calendar=expect_full_calendar,
    )

    overall_status = "PASS" if (validation_df["status"] == "PASS").all() else "FAIL"

    # Prepare readable rounded copies for CSV export
    exports: dict[Path, pd.DataFrame] = {
        HOURLY_ENRICHED_FILE: round_for_export(hourly_df, decimals=2),
        DAILY_SUMMARY_FILE: round_for_export(daily_df, decimals=2),
        MONTHLY_SUMMARY_FILE: round_for_export(monthly_df, decimals=2),
        SEASONAL_SUMMARY_FILE: round_for_export(seasonal_df, decimals=2),
        CITY_COMPARISON_FILE: round_for_export(city_df, decimals=2),
        EXTREME_EVENTS_FILE: round_for_export(extreme_df, decimals=2),
        WIND_DISTRIBUTION_FILE: round_for_export(wind_dist_df, decimals=2),
    }

    report_payload: dict[str, Any] = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source_dataset": (
            str(data_file.relative_to(PROJECT_DIR)).replace("\\", "/")
            if data_file.resolve().is_relative_to(PROJECT_DIR.resolve())
            else str(data_file).replace("\\", "/")
        ),
        "overall_status": overall_status,
        "datasets": {
            path.name: {"rows": int(len(tbl)), "columns": int(len(tbl.columns))}
            for path, tbl in exports.items()
        },
        "validation_checks": validation_df.to_dict(orient="records"),
    }

    if save_outputs:
        ANALYTICS_FOLDER.mkdir(parents=True, exist_ok=True)
        for path, tbl in exports.items():
            # utf-8-sig ensures symbols like °C display properly in Excel 2021
            tbl.to_csv(path, index=False, encoding="utf-8-sig")
        validation_df.to_csv(ANALYTICS_VALIDATION_CSV, index=False, encoding="utf-8-sig")
        with open(ANALYTICS_VALIDATION_JSON, "w", encoding="utf-8") as f:
            json.dump(report_payload, f, indent=2, ensure_ascii=False)

    return {
        "overall_status": overall_status,
        "hourly_df": hourly_df,
        "daily_df": daily_df,
        "monthly_df": monthly_df,
        "seasonal_df": seasonal_df,
        "city_df": city_df,
        "extreme_df": extreme_df,
        "wind_dist_df": wind_dist_df,
        "validation_df": validation_df,
        "report_payload": report_payload,
    }


def print_console_summary(output: dict[str, Any]) -> None:
    """Print concise build and validation results."""
    validation_df: pd.DataFrame = output["validation_df"]
    payload: dict[str, Any] = output["report_payload"]
    print("\n========== ANALYTICS PIPELINE REPORT ==========")
    print(f"Overall status: {payload['overall_status']}")
    print("\n--- DATASETS CREATED (data/processed/analytics/) ---")
    for name, info in payload["datasets"].items():
        print(f"  - {name:<40} {info['rows']:>7,} rows x {info['columns']:>2} cols")

    print("\n--- VALIDATION & RECONCILIATION CHECKS ---")
    for _, row in validation_df.iterrows():
        print(f"  [{row['status']}] {row['check']}: {row['detail']}")

    print("\n--- CITY COMPARISON SNAPSHOT ---")
    cols = [
        "city",
        "temp_mean_c",
        "temp_min_c",
        "temp_max_c",
        "humidity_mean_pct",
        "total_precipitation_mm",
        "rainy_days",
        "wind_speed_max_kmh",
        "prevailing_wind_direction",
    ]
    print(output["city_df"][cols].round(2).to_string(index=False))


def main() -> int:
    output = run_analytics_pipeline(DATA_FILE, save_outputs=True, expect_full_calendar=True)
    print_console_summary(output)
    return 0 if output["overall_status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
