"""Data quality investigation pipeline for India Urban Weather (ERA5).

Validates the processed master dataset against raw API files without
modifying any files in ``data/raw/`` and without deleting unusual or
suspicious observations from ``data/processed/india_urban_weather.csv``.

Every check is assigned one of four classifications:
- ``invalid``: Structural, schema, type, or physically impossible errors.
- ``suspicious``: Technically possible values or mild cross-variable
  inconsistencies that warrant domain review (e.g., rounding drift).
- ``unusual``: Statistically extreme or rapid-change observations within
  physical limits (kept for meteorological investigation).
- ``info``: Informational boundary or baseline counts (valid records).

Run from the project root:
    .\\.venv\\Scripts\\python.exe python\\validate_data.py
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

PROJECT_DIR = Path(__file__).resolve().parents[1]
RAW_FOLDER = PROJECT_DIR / "data" / "raw"
PROCESSED_FOLDER = PROJECT_DIR / "data" / "processed"
DATA_FILE = PROCESSED_FOLDER / "india_urban_weather.csv"

SUMMARY_REPORT_FILE = PROCESSED_FOLDER / "quality_investigation.csv"
FLAGGED_RECORDS_FILE = PROCESSED_FOLDER / "quality_flagged_records.csv"
CITY_SUMMARY_FILE = PROCESSED_FOLDER / "quality_city_summary.csv"
JSON_REPORT_FILE = PROCESSED_FOLDER / "quality_report.json"

EXPECTED_CITIES = ("Delhi", "Mumbai", "Bengaluru", "Kolkata")
EXPECTED_START = pd.Timestamp("2024-01-01 00:00:00")
EXPECTED_END = pd.Timestamp("2025-12-31 23:00:00")
EXPECTED_TIMEZONE = "Asia/Kolkata"
EXPECTED_UTC_OFFSET_SECONDS = 19800

EXPECTED_COLUMNS = (
    "city",
    "time",
    "temperature_2m",
    "relative_humidity_2m",
    "dew_point_2m",
    "precipitation",
    "wind_speed_10m",
    "wind_direction_10m",
    "cloud_cover",
)

NUMERIC_COLUMNS = (
    "temperature_2m",
    "relative_humidity_2m",
    "dew_point_2m",
    "precipitation",
    "wind_speed_10m",
    "wind_direction_10m",
    "cloud_cover",
)

EXPECTED_UNITS = {
    "time": "iso8601",
    "temperature_2m": "°C",
    "relative_humidity_2m": "%",
    "dew_point_2m": "°C",
    "precipitation": "mm",
    "wind_speed_10m": "km/h",
    "wind_direction_10m": "°",
    "cloud_cover": "%",
}

# Thresholds for suspicious & unusual checks (kept explicit for transparency)
FLATLINE_HOURS_THRESHOLD = 12
MAGNUS_RH_TOLERANCE_PCT = 2.0
TEMP_HOURLY_JUMP_C = 8.0
RH_HOURLY_JUMP_PCT = 30.0
WIND_HOURLY_JUMP_KMH = 20.0
HEAVY_PRECIP_MM = 10.0
LOW_CLOUD_THRESHOLD_PCT = 20.0
SIGNIFICANT_PRECIP_MM = 1.0


# ---------------------------------------------------------------------------
# Helper functions
# ---------------------------------------------------------------------------


def make_result(
    category: str,
    check: str,
    classification: str,
    rule: str,
    flagged_records: int,
    total_records: int,
    notes: str = "",
) -> dict[str, Any]:
    """Create a standardized check result row."""
    flagged_int = int(flagged_records)
    pct = round((flagged_int / total_records) * 100, 4) if total_records > 0 else 0.0

    if classification == "info":
        status = "INFO"
    elif flagged_int == 0:
        status = "PASS"
    elif classification == "invalid":
        status = "FAIL"
    else:
        status = "REVIEW"

    return {
        "category": category,
        "check": check,
        "classification": classification,
        "rule": rule,
        "flagged_records": flagged_int,
        "pct_of_dataset": pct,
        "status": status,
        "notes": notes,
    }


def extract_flagged_rows(
    df: pd.DataFrame,
    mask: pd.Series,
    check_name: str,
    classification: str,
    metric_col: str | None = None,
    detail_series: pd.Series | str | None = None,
    max_rows: int = 500,
) -> pd.DataFrame:
    """Capture flagged observations into a consistent investigation table."""
    subset = df.loc[mask].copy()
    if subset.empty:
        return pd.DataFrame(
            columns=[
                "city",
                "time",
                "check",
                "classification",
                "metric",
                "value",
                "temperature_2m",
                "relative_humidity_2m",
                "dew_point_2m",
                "precipitation",
                "wind_speed_10m",
                "wind_direction_10m",
                "cloud_cover",
                "detail",
            ]
        )

    subset = subset.head(max_rows)
    out = pd.DataFrame(
        {
            "city": subset["city"].astype(str) if "city" in subset else "",
            "time": (
                subset["time"].dt.strftime("%Y-%m-%dT%H:%M").fillna(subset["time_raw"])
                if "time" in subset and pd.api.types.is_datetime64_any_dtype(subset["time"])
                else subset.get("time_raw", "")
            ),
            "check": check_name,
            "classification": classification,
            "metric": metric_col or "",
            "value": subset[metric_col] if metric_col and metric_col in subset else np.nan,
        }
    )

    for col in NUMERIC_COLUMNS:
        out[col] = subset[col] if col in subset else np.nan

    if isinstance(detail_series, pd.Series):
        out["detail"] = detail_series.loc[subset.index].astype(str).values
    elif isinstance(detail_series, str):
        out["detail"] = detail_series
    else:
        out["detail"] = ""

    return out


def compute_magnus_rh(temp_c: pd.Series, dew_point_c: pd.Series) -> pd.Series:
    """Estimate relative humidity (%) from temperature and dew point (Magnus formula)."""
    es = np.exp((17.625 * temp_c) / (243.04 + temp_c))
    e = np.exp((17.625 * dew_point_c) / (243.04 + dew_point_c))
    return 100.0 * (e / es)


def compute_max_streak_lengths(df: pd.DataFrame, column: str) -> pd.Series:
    """Return the consecutive identical-value streak length for each row within city."""
    return df.groupby("city", sort=False)[column].transform(
        lambda s: s.groupby((s != s.shift()).cumsum()).transform("size")
    )


def compute_per_city_iqr_flags(
    df: pd.DataFrame,
    column: str,
    multiplier: float = 1.5,
) -> tuple[pd.Series, dict[str, tuple[float, float]]]:
    """Flag per-city Tukey IQR outliers for a variable."""
    flags = pd.Series(False, index=df.index)
    bounds: dict[str, tuple[float, float]] = {}

    for city, group in df.groupby("city", sort=True):
        values = group[column].dropna()
        q1 = float(values.quantile(0.25))
        q3 = float(values.quantile(0.75))
        iqr = q3 - q1
        lower = q1 - multiplier * iqr
        upper = q3 + multiplier * iqr
        bounds[str(city)] = (round(lower, 2), round(upper, 2))
        if iqr > 0:
            city_mask = (group[column] < lower) | (group[column] > upper)
            flags.loc[group.index] = city_mask.fillna(False)

    return flags, bounds


def inspect_raw_metadata_and_integrity(
    master_raw_df: pd.DataFrame,
) -> tuple[list[dict[str, Any]], dict[str, dict[str, Any]]]:
    """Compare raw JSON metadata and raw city CSVs against the master processed file."""
    results: list[dict[str, Any]] = []
    city_meta: dict[str, dict[str, Any]] = {}
    total_rows = len(master_raw_df)

    raw_frames: list[pd.DataFrame] = []
    missing_raw_files: list[str] = []
    metadata_mismatches: list[str] = []

    for city in EXPECTED_CITIES:
        json_path = RAW_FOLDER / f"{city.lower()}_weather.json"
        csv_path = RAW_FOLDER / f"{city.lower()}_weather.csv"

        if not json_path.exists() or not csv_path.exists():
            missing_raw_files.append(city)
            continue

        with open(json_path, "r", encoding="utf-8") as f:
            payload = json.load(f)

        tz = payload.get("timezone")
        utc_off = payload.get("utc_offset_seconds")
        units = payload.get("hourly_units", {})

        if tz != EXPECTED_TIMEZONE or utc_off != EXPECTED_UTC_OFFSET_SECONDS:
            metadata_mismatches.append(f"{city}: tz={tz}, utc_offset={utc_off}")

        for var, expected_unit in EXPECTED_UNITS.items():
            if units.get(var) != expected_unit:
                metadata_mismatches.append(
                    f"{city}: unit {var}={units.get(var)} (expected {expected_unit})"
                )

        city_meta[city] = {
            "grid_latitude": payload.get("latitude"),
            "grid_longitude": payload.get("longitude"),
            "elevation_m": payload.get("elevation"),
            "timezone": tz,
            "utc_offset_seconds": utc_off,
        }

        raw_frames.append(pd.read_csv(csv_path))

    results.append(
        make_result(
            "Raw Integrity",
            "Raw city files present",
            "invalid",
            "Both JSON and CSV exist in data/raw/ for every city",
            len(missing_raw_files),
            len(EXPECTED_CITIES),
            f"Missing: {missing_raw_files}" if missing_raw_files else "All 4 raw JSON/CSV pairs found",
        )
    )

    results.append(
        make_result(
            "Raw Integrity",
            "Raw JSON timezone and unit consistency",
            "invalid",
            f"timezone == {EXPECTED_TIMEZONE}, utc_offset_seconds == {EXPECTED_UTC_OFFSET_SECONDS}, matching units",
            len(metadata_mismatches),
            len(EXPECTED_CITIES),
            "; ".join(metadata_mismatches) if metadata_mismatches else "All cities share Asia/Kolkata & identical units",
        )
    )

    if raw_frames and len(missing_raw_files) == 0:
        concat_raw = pd.concat(raw_frames, ignore_index=True)
        matches_exact = (
            list(concat_raw.columns) == list(master_raw_df.columns)
            and len(concat_raw) == len(master_raw_df)
            and concat_raw.sort_values(["city", "time"]).reset_index(drop=True).equals(
                master_raw_df.sort_values(["city", "time"]).reset_index(drop=True)
            )
        )
        diff_count = 0 if matches_exact else max(abs(len(concat_raw) - len(master_raw_df)), 1)
        results.append(
            make_result(
                "Raw Integrity",
                "Master CSV matches concatenated raw CSVs",
                "invalid",
                "Processed india_urban_weather.csv equals union of raw city CSVs",
                diff_count,
                total_rows,
                "Exact match (no silent edits or deletions)" if matches_exact else "Mismatch detected between raw and processed data",
            )
        )

    return results, city_meta


# ---------------------------------------------------------------------------
# Main pipeline
# ---------------------------------------------------------------------------


def run_validation_pipeline(
    data_file: Path = DATA_FILE,
    save_outputs: bool = True,
) -> dict[str, Any]:
    """Run all data-quality checks and optionally write report files."""
    if not data_file.exists():
        raise FileNotFoundError(f"Master dataset not found: {data_file}")

    # Load raw CSV without mutating types first so we can audit dtype/coercion cleanly.
    raw_df = pd.read_csv(data_file)
    total_rows = len(raw_df)
    results: list[dict[str, Any]] = []
    flagged_chunks: list[pd.DataFrame] = []

    expected_hours_index = pd.date_range(EXPECTED_START, EXPECTED_END, freq="h")
    expected_hours_per_city = len(expected_hours_index)
    expected_total_rows = expected_hours_per_city * len(EXPECTED_CITIES)

    # 1. Raw file metadata & lineage integrity
    raw_results, city_meta = inspect_raw_metadata_and_integrity(raw_df)
    results.extend(raw_results)

    # 2. Schema checks
    missing_cols = [c for c in EXPECTED_COLUMNS if c not in raw_df.columns]
    extra_cols = [c for c in raw_df.columns if c not in EXPECTED_COLUMNS]
    results.append(
        make_result(
            "Schema",
            "Missing required columns",
            "invalid",
            "All 9 expected columns must be present",
            len(missing_cols),
            len(EXPECTED_COLUMNS),
            f"Missing: {missing_cols}" if missing_cols else "All expected columns present",
        )
    )
    results.append(
        make_result(
            "Schema",
            "Unexpected extra columns",
            "suspicious",
            "No undocumented columns beyond expected schema",
            len(extra_cols),
            len(raw_df.columns),
            f"Extra: {extra_cols}" if extra_cols else "No unexpected columns",
        )
    )
    results.append(
        make_result(
            "Schema",
            "Total row count matches expected calendar",
            "invalid",
            f"Rows == {expected_total_rows:,} ({expected_hours_per_city:,} hrs/city x {len(EXPECTED_CITIES)} cities)",
            abs(total_rows - expected_total_rows),
            expected_total_rows,
            f"Observed {total_rows:,} rows (2024 is a leap year: 366 days + 365 days = 731 days)",
        )
    )

    # Stop early if critical columns are missing
    if missing_cols:
        raise ValueError(f"Cannot continue validation; missing columns: {missing_cols}")

    # 3. Data type & parsing audit
    df = raw_df.copy()
    df["time_raw"] = df["time"].astype(str)

    city_is_text = pd.api.types.is_string_dtype(raw_df["city"]) or raw_df["city"].dtype == object
    results.append(
        make_result(
            "Data Types",
            "City column is string/text dtype",
            "invalid",
            "city column must be text dtype",
            0 if city_is_text else total_rows,
            total_rows,
            f"Observed dtype: {raw_df['city'].dtype}",
        )
    )

    coercion_errors = 0
    non_numeric_notes: list[str] = []
    for col in NUMERIC_COLUMNS:
        raw_non_null = raw_df[col].notna()
        coerced = pd.to_numeric(raw_df[col], errors="coerce")
        bad_mask = raw_non_null & coerced.isna()
        bad_count = int(bad_mask.sum())
        if not pd.api.types.is_numeric_dtype(raw_df[col]) or bad_count > 0:
            non_numeric_notes.append(f"{col} (dtype={raw_df[col].dtype}, failed_coerce={bad_count})")
            coercion_errors += bad_count
            if bad_count > 0:
                flagged_chunks.append(
                    extract_flagged_rows(
                        df,
                        bad_mask,
                        f"Non-numeric value in {col}",
                        "invalid",
                        metric_col=col,
                    )
                )
        df[col] = coerced

    results.append(
        make_result(
            "Data Types",
            "Numeric columns valid numeric dtype",
            "invalid",
            "All 7 weather variables must be numeric without coercion errors",
            coercion_errors,
            total_rows,
            "; ".join(non_numeric_notes) if non_numeric_notes else "All 7 weather variables are numeric (float64/int64)",
        )
    )

    # Timestamp parsing
    df["time"] = pd.to_datetime(raw_df["time"], format="%Y-%m-%dT%H:%M", errors="coerce")
    invalid_time_mask = df["time"].isna()
    results.append(
        make_result(
            "Timestamps",
            "Invalid or unparseable timestamps",
            "invalid",
            "time matches ISO 8601 format YYYY-MM-DDTHH:MM",
            int(invalid_time_mask.sum()),
            total_rows,
            "All timestamps parsed cleanly" if invalid_time_mask.sum() == 0 else "Unparseable timestamp values detected",
        )
    )
    if invalid_time_mask.any():
        flagged_chunks.append(
            extract_flagged_rows(df, invalid_time_mask, "Invalid timestamp", "invalid")
        )

    # 4. Missing values
    total_missing_cells = int(raw_df[list(EXPECTED_COLUMNS)].isna().sum().sum())
    per_col_missing = {
        col: int(raw_df[col].isna().sum()) for col in EXPECTED_COLUMNS if raw_df[col].isna().sum() > 0
    }
    results.append(
        make_result(
            "Completeness",
            "Missing values (all columns)",
            "invalid",
            "No NaN/null values in any required column",
            total_missing_cells,
            total_rows * len(EXPECTED_COLUMNS),
            f"Per-column nulls: {per_col_missing}" if per_col_missing else "Zero missing values across all 9 columns",
        )
    )

    # Sort deterministically for continuity and jump checks
    df = df.sort_values(["city", "time"], kind="mergesort").reset_index(drop=True)

    # 5. City & date range checks
    unexpected_city_mask = ~df["city"].isin(EXPECTED_CITIES)
    missing_cities = [c for c in EXPECTED_CITIES if c not in set(df["city"].dropna().unique())]
    unexpected_city_vals = sorted(df.loc[unexpected_city_mask, "city"].dropna().unique().tolist())

    results.append(
        make_result(
            "Coverage",
            "Unexpected city names",
            "invalid",
            f"city in {list(EXPECTED_CITIES)}",
            int(unexpected_city_mask.sum()),
            total_rows,
            f"Unexpected: {unexpected_city_vals}" if unexpected_city_vals else "Only the 4 target cities present",
        )
    )
    results.append(
        make_result(
            "Coverage",
            "Missing expected cities",
            "invalid",
            "All 4 target cities must be present",
            len(missing_cities),
            len(EXPECTED_CITIES),
            f"Missing: {missing_cities}" if missing_cities else "Delhi, Mumbai, Bengaluru, Kolkata all present",
        )
    )
    if unexpected_city_mask.any():
        flagged_chunks.append(
            extract_flagged_rows(df, unexpected_city_mask, "Unexpected city name", "invalid")
        )

    out_of_range_date_mask = df["time"].notna() & (
        (df["time"] < EXPECTED_START) | (df["time"] > EXPECTED_END)
    )
    results.append(
        make_result(
            "Coverage",
            "Timestamps outside expected date range",
            "invalid",
            f"{EXPECTED_START:%Y-%m-%d %H:%M} <= time <= {EXPECTED_END:%Y-%m-%d %H:%M}",
            int(out_of_range_date_mask.sum()),
            total_rows,
            f"Observed range: {df['time'].min()} to {df['time'].max()}",
        )
    )
    if out_of_range_date_mask.any():
        flagged_chunks.append(
            extract_flagged_rows(df, out_of_range_date_mask, "Timestamp out of expected range", "invalid")
        )

    # 6. Duplicates
    dup_city_hour_mask = df.duplicated(subset=["city", "time"], keep=False)
    dup_exact_mask = raw_df.duplicated(keep=False)
    results.append(
        make_result(
            "Uniqueness",
            "Duplicate city-hour records",
            "invalid",
            "Unique (city, time) primary key",
            int(df.duplicated(subset=["city", "time"]).sum()),
            total_rows,
            f"Rows involved in duplicate keys: {int(dup_city_hour_mask.sum())}",
        )
    )
    results.append(
        make_result(
            "Uniqueness",
            "Exact duplicate full rows",
            "invalid",
            "No identical rows across all columns",
            int(raw_df.duplicated().sum()),
            total_rows,
            f"Rows involved in exact duplicates: {int(dup_exact_mask.sum())}",
        )
    )
    if dup_city_hour_mask.any():
        flagged_chunks.append(
            extract_flagged_rows(df, dup_city_hour_mask, "Duplicate city-hour record", "invalid")
        )

    # 7. Hourly continuity & missing timestamps per city
    irregular_intervals_total = 0
    missing_hours_total = 0
    continuity_notes: list[str] = []

    for city in EXPECTED_CITIES:
        city_times = df.loc[df["city"] == city, "time"].dropna()
        diffs = city_times.diff()
        irregular = int((diffs.notna() & (diffs != pd.Timedelta(hours=1))).sum())
        missing_hrs = int(len(expected_hours_index.difference(pd.DatetimeIndex(city_times))))
        irregular_intervals_total += irregular
        missing_hours_total += missing_hrs
        if irregular > 0 or missing_hrs > 0:
            continuity_notes.append(f"{city}: {irregular} irregular gaps, {missing_hrs} missing hours")

    results.append(
        make_result(
            "Continuity",
            "Irregular hourly intervals",
            "invalid",
            "Consecutive timestamps within each city differ by exactly 1 hour",
            irregular_intervals_total,
            total_rows,
            "; ".join(continuity_notes) if continuity_notes else "Every city has an unbroken 1-hour cadence",
        )
    )
    results.append(
        make_result(
            "Continuity",
            "Missing hourly timestamps vs full calendar",
            "invalid",
            f"Every city contains all {expected_hours_per_city:,} expected hours",
            missing_hours_total,
            expected_total_rows,
            "Zero missing hours across all cities" if missing_hours_total == 0 else "; ".join(continuity_notes),
        )
    )

    # 8. Physical range & boundary checks (invalid)
    physical_checks: list[tuple[str, str, str, pd.Series, str | None, str]] = [
        (
            "Physical Range",
            "Temperature below -20°C",
            "temperature_2m < -20",
            df["temperature_2m"] < -20,
            "temperature_2m",
            "Lower plausible bound for Indian urban surface temperature",
        ),
        (
            "Physical Range",
            "Temperature above 60°C",
            "temperature_2m > 60",
            df["temperature_2m"] > 60,
            "temperature_2m",
            "Upper plausible bound for surface air temperature",
        ),
        (
            "Physical Range",
            "Relative humidity below 0%",
            "relative_humidity_2m < 0",
            df["relative_humidity_2m"] < 0,
            "relative_humidity_2m",
            "Humidity cannot be negative",
        ),
        (
            "Physical Range",
            "Relative humidity above 100%",
            "relative_humidity_2m > 100",
            df["relative_humidity_2m"] > 100,
            "relative_humidity_2m",
            "Humidity cannot exceed 100%",
        ),
        (
            "Physical Range",
            "Dew point below -50°C or above 60°C",
            "dew_point_2m < -50 OR dew_point_2m > 60",
            (df["dew_point_2m"] < -50) | (df["dew_point_2m"] > 60),
            "dew_point_2m",
            "Plausible atmospheric dew point range",
        ),
        (
            "Physical Range",
            "Negative precipitation",
            "precipitation < 0",
            df["precipitation"] < 0,
            "precipitation",
            "Precipitation cannot be negative",
        ),
        (
            "Physical Range",
            "Negative wind speed",
            "wind_speed_10m < 0",
            df["wind_speed_10m"] < 0,
            "wind_speed_10m",
            "Wind speed cannot be negative",
        ),
        (
            "Physical Range",
            "Invalid wind direction",
            "wind_direction_10m < 0 OR wind_direction_10m > 360",
            (df["wind_direction_10m"] < 0) | (df["wind_direction_10m"] > 360),
            "wind_direction_10m",
            "Corrected rule: 360° is valid (equivalent to 0° / North)",
        ),
        (
            "Physical Range",
            "Cloud cover outside 0-100%",
            "cloud_cover < 0 OR cloud_cover > 100",
            (df["cloud_cover"] < 0) | (df["cloud_cover"] > 100),
            "cloud_cover",
            "Cloud cover is a percentage in [0, 100]",
        ),
        (
            "Physical Consistency",
            "Dew point above temperature",
            "dew_point_2m > temperature_2m",
            df["dew_point_2m"] > df["temperature_2m"],
            "dew_point_2m",
            "Dew point cannot physically exceed air temperature",
        ),
    ]

    for category, name, rule, mask, metric, note in physical_checks:
        clean_mask = mask.fillna(False)
        results.append(make_result(category, name, "invalid", rule, int(clean_mask.sum()), total_rows, note))
        if clean_mask.any():
            flagged_chunks.append(
                extract_flagged_rows(df, clean_mask, name, "invalid", metric_col=metric)
            )

    # Informational wind direction boundary counts (NOT errors)
    wind_eq_360 = df["wind_direction_10m"] == 360
    wind_eq_0 = df["wind_direction_10m"] == 0
    results.append(
        make_result(
            "Boundary Info",
            "Wind direction exactly 360° (North)",
            "info",
            "wind_direction_10m == 360",
            int(wind_eq_360.sum()),
            total_rows,
            "Valid observation: ERA5/Open-Meteo encodes due North as 360° (previously mis-flagged)",
        )
    )
    results.append(
        make_result(
            "Boundary Info",
            "Wind direction exactly 0° (North)",
            "info",
            "wind_direction_10m == 0",
            int(wind_eq_0.sum()),
            total_rows,
            f"Observed wind direction min={df['wind_direction_10m'].min()}°, max={df['wind_direction_10m'].max()}°",
        )
    )

    # 9. Suspicious cross-variable & sensor consistency checks
    rh_100_td_below_t = (df["relative_humidity_2m"] == 100) & (df["dew_point_2m"] < df["temperature_2m"])
    td_gap = (df["temperature_2m"] - df["dew_point_2m"]).round(2)
    results.append(
        make_result(
            "Suspicious Consistency",
            "RH = 100% while dew point < temperature",
            "suspicious",
            "relative_humidity_2m == 100 AND dew_point_2m < temperature_2m",
            int(rh_100_td_below_t.sum()),
            total_rows,
            (
                f"Max (T - Td) gap = {td_gap.loc[rh_100_td_below_t].max():.2f}°C (typical 0.1°C rounding drift)"
                if rh_100_td_below_t.any()
                else "No rounding discrepancy observed"
            ),
        )
    )
    if rh_100_td_below_t.any():
        flagged_chunks.append(
            extract_flagged_rows(
                df,
                rh_100_td_below_t,
                "RH = 100% while dew point < temperature",
                "suspicious",
                metric_col="relative_humidity_2m",
                detail_series="T - Td = " + td_gap.astype(str) + "°C (likely rounding)",
            )
        )

    rh_magnus = compute_magnus_rh(df["temperature_2m"], df["dew_point_2m"])
    rh_diff = (df["relative_humidity_2m"] - rh_magnus).abs().round(2)
    rh_mismatch = rh_diff > MAGNUS_RH_TOLERANCE_PCT
    results.append(
        make_result(
            "Suspicious Consistency",
            f"RH vs Magnus-derived RH differs by > {MAGNUS_RH_TOLERANCE_PCT:.0f}%",
            "suspicious",
            f"|relative_humidity_2m - RH_magnus(T, Td)| > {MAGNUS_RH_TOLERANCE_PCT}",
            int(rh_mismatch.sum()),
            total_rows,
            f"Max observed discrepancy across dataset: {rh_diff.max():.2f} percentage points",
        )
    )
    if rh_mismatch.any():
        flagged_chunks.append(
            extract_flagged_rows(
                df,
                rh_mismatch,
                f"RH vs Magnus-derived RH differs by > {MAGNUS_RH_TOLERANCE_PCT:.0f}%",
                "suspicious",
                metric_col="relative_humidity_2m",
                detail_series="diff=" + rh_diff.astype(str) + "% pts",
            )
        )

    precip_clear_sky = (df["precipitation"] > 0) & (df["cloud_cover"] == 0)
    results.append(
        make_result(
            "Suspicious Consistency",
            "Precipitation > 0 mm with 0% cloud cover",
            "suspicious",
            "precipitation > 0 AND cloud_cover == 0",
            int(precip_clear_sky.sum()),
            total_rows,
            "Possible timing mismatch: ERA5 precipitation is hourly accumulation vs instantaneous cloud cover",
        )
    )
    if precip_clear_sky.any():
        flagged_chunks.append(
            extract_flagged_rows(
                df,
                precip_clear_sky,
                "Precipitation > 0 mm with 0% cloud cover",
                "suspicious",
                metric_col="precipitation",
                detail_series="cloud_cover=0%",
            )
        )

    heavy_precip_low_cloud = (df["precipitation"] >= SIGNIFICANT_PRECIP_MM) & (
        df["cloud_cover"] < LOW_CLOUD_THRESHOLD_PCT
    )
    results.append(
        make_result(
            "Suspicious Consistency",
            f"Precipitation >= {SIGNIFICANT_PRECIP_MM:.1f} mm with < {LOW_CLOUD_THRESHOLD_PCT:.0f}% cloud cover",
            "suspicious",
            f"precipitation >= {SIGNIFICANT_PRECIP_MM} AND cloud_cover < {LOW_CLOUD_THRESHOLD_PCT}",
            int(heavy_precip_low_cloud.sum()),
            total_rows,
            "Review convective/clearing-hour timing in ERA5 grid cell; retained in dataset",
        )
    )
    if heavy_precip_low_cloud.any():
        flagged_chunks.append(
            extract_flagged_rows(
                df,
                heavy_precip_low_cloud,
                f"Precipitation >= {SIGNIFICANT_PRECIP_MM:.1f} mm with < {LOW_CLOUD_THRESHOLD_PCT:.0f}% cloud cover",
                "suspicious",
                metric_col="precipitation",
                detail_series="cloud_cover=" + df["cloud_cover"].astype(str) + "%",
            )
        )

    calm_wind = df["wind_speed_10m"] == 0
    results.append(
        make_result(
            "Boundary Info",
            "Calm wind hours (wind speed = 0 km/h)",
            "info",
            "wind_speed_10m == 0",
            int(calm_wind.sum()),
            total_rows,
            "Valid calm condition; wind direction is nominal/arbitrary when speed is 0",
        )
    )
    if calm_wind.any():
        flagged_chunks.append(
            extract_flagged_rows(
                df,
                calm_wind,
                "Calm wind hours (wind speed = 0 km/h)",
                "info",
                metric_col="wind_speed_10m",
                detail_series="direction=" + df["wind_direction_10m"].astype(str) + "° (nominal during calm)",
            )
        )

    # Flatline (stuck sensor / constant reading) checks
    for col in ("temperature_2m", "relative_humidity_2m", "dew_point_2m", "wind_speed_10m"):
        streaks = compute_max_streak_lengths(df, col)
        flat_mask = streaks >= FLATLINE_HOURS_THRESHOLD
        results.append(
            make_result(
                "Suspicious Consistency",
                f"Flatline {col} (>= {FLATLINE_HOURS_THRESHOLD} consecutive identical hrs)",
                "suspicious",
                f"consecutive identical {col} within city >= {FLATLINE_HOURS_THRESHOLD}",
                int(flat_mask.sum()),
                total_rows,
                f"Max observed constant streak: {int(streaks.max())} consecutive hours",
            )
        )
        if flat_mask.any():
            flagged_chunks.append(
                extract_flagged_rows(
                    df,
                    flat_mask,
                    f"Flatline {col}",
                    "suspicious",
                    metric_col=col,
                    detail_series="streak=" + streaks.astype(str) + "h",
                )
            )

    # 10. Statistically unusual observations (retained — never deleted!)
    for col, label in (
        ("temperature_2m", "temperature"),
        ("relative_humidity_2m", "relative humidity"),
        ("dew_point_2m", "dew point"),
        ("wind_speed_10m", "wind speed"),
    ):
        iqr_mask, bounds = compute_per_city_iqr_flags(df, col, multiplier=1.5)
        bounds_note = "; ".join(f"{c}: [{lo}, {hi}]" for c, (lo, hi) in bounds.items())
        results.append(
            make_result(
                "Statistical Outliers",
                f"Per-city IQR outliers: {label}",
                "unusual",
                f"Outside [Q1 - 1.5*IQR, Q3 + 1.5*IQR] within city for {col}",
                int(iqr_mask.sum()),
                total_rows,
                f"Valid extremes retained. City bounds: {bounds_note}",
            )
        )
        if iqr_mask.any():
            iqr_subset = df.loc[iqr_mask].copy()
            city_medians = df.groupby("city")[col].transform("median").loc[iqr_mask]
            iqr_subset["_abs_dev"] = (iqr_subset[col] - city_medians).abs()
            sampled_idx = (
                iqr_subset.sort_values(["city", "_abs_dev"], ascending=[True, False])
                .groupby("city", sort=False)
                .head(25)
                .index
            )
            sampled_mask = df.index.isin(sampled_idx)
            flagged_chunks.append(
                extract_flagged_rows(
                    df,
                    pd.Series(sampled_mask, index=df.index),
                    f"Per-city IQR outliers: {label}",
                    "unusual",
                    metric_col=col,
                    detail_series="Top 25 most extreme per city (1.5xIQR outlier, retained)",
                    max_rows=100,
                )
            )

    heavy_rain_mask = df["precipitation"] >= HEAVY_PRECIP_MM
    rainy_hours = df.loc[df["precipitation"] > 0, "precipitation"]
    p99_rain = round(float(rainy_hours.quantile(0.99)), 2) if not rainy_hours.empty else 0.0
    results.append(
        make_result(
            "Statistical Outliers",
            f"Heavy hourly precipitation (>= {HEAVY_PRECIP_MM:.0f} mm/hr)",
            "unusual",
            f"precipitation >= {HEAVY_PRECIP_MM}",
            int(heavy_rain_mask.sum()),
            total_rows,
            f"Rainy hours (>0 mm): {len(rainy_hours):,}; 99th pct of rainy hours: {p99_rain} mm; max: {df['precipitation'].max():.1f} mm",
        )
    )
    if heavy_rain_mask.any():
        flagged_chunks.append(
            extract_flagged_rows(
                df,
                heavy_rain_mask,
                f"Heavy hourly precipitation (>= {HEAVY_PRECIP_MM:.0f} mm/hr)",
                "unusual",
                metric_col="precipitation",
                detail_series="Extreme monsoon/convective rainfall candidate (retained)",
            )
        )

    # Rapid hour-over-hour jumps within each city
    jump_specs = [
        ("temperature_2m", TEMP_HOURLY_JUMP_C, "°C", "Rapid temperature change"),
        ("relative_humidity_2m", RH_HOURLY_JUMP_PCT, "%", "Rapid humidity change"),
        ("wind_speed_10m", WIND_HOURLY_JUMP_KMH, " km/h", "Rapid wind speed change"),
    ]
    for col, threshold, unit, label in jump_specs:
        diff_series = df.groupby("city", sort=False)[col].diff()
        jump_mask = diff_series.abs() >= threshold
        max_abs = float(diff_series.abs().max()) if diff_series.notna().any() else 0.0
        results.append(
            make_result(
                "Statistical Outliers",
                f"{label} (|Δ/hr| >= {threshold}{unit})",
                "unusual",
                f"abs({col}(t) - {col}(t-1)) >= {threshold} within city",
                int(jump_mask.sum()),
                total_rows,
                f"Max observed 1-hour step: {max_abs:.2f}{unit} (retained)",
            )
        )
        if jump_mask.any():
            flagged_chunks.append(
                extract_flagged_rows(
                    df,
                    jump_mask,
                    f"{label} (|Δ/hr| >= {threshold}{unit})",
                    "unusual",
                    metric_col=col,
                    detail_series="delta_1h=" + diff_series.round(2).astype(str) + unit,
                )
            )

    # 11. Build per-city summary table
    city_rows: list[dict[str, Any]] = []
    for city in EXPECTED_CITIES:
        cdf = df[df["city"] == city]
        if cdf.empty:
            continue
        meta = city_meta.get(city, {})
        diffs = cdf["time"].diff()
        irregular = int((diffs.notna() & (diffs != pd.Timedelta(hours=1))).sum())
        row: dict[str, Any] = {
            "city": city,
            "grid_latitude": meta.get("grid_latitude"),
            "grid_longitude": meta.get("grid_longitude"),
            "elevation_m": meta.get("elevation_m"),
            "rows": int(len(cdf)),
            "start_time": cdf["time"].min().strftime("%Y-%m-%dT%H:%M"),
            "end_time": cdf["time"].max().strftime("%Y-%m-%dT%H:%M"),
            "missing_values": int(cdf[list(EXPECTED_COLUMNS)].isna().sum().sum()),
            "duplicate_timestamps": int(cdf["time"].duplicated().sum()),
            "irregular_intervals": irregular,
            "wind_dir_360_count": int((cdf["wind_direction_10m"] == 360).sum()),
            "rainy_hours": int((cdf["precipitation"] > 0).sum()),
            "total_precipitation_mm": round(float(cdf["precipitation"].sum()), 1),
            "temp_min_c": round(float(cdf["temperature_2m"].min()), 1),
            "temp_mean_c": round(float(cdf["temperature_2m"].mean()), 2),
            "temp_max_c": round(float(cdf["temperature_2m"].max()), 1),
            "humidity_mean_pct": round(float(cdf["relative_humidity_2m"].mean()), 2),
            "dew_point_mean_c": round(float(cdf["dew_point_2m"].mean()), 2),
            "wind_speed_mean_kmh": round(float(cdf["wind_speed_10m"].mean()), 2),
            "wind_speed_max_kmh": round(float(cdf["wind_speed_10m"].max()), 1),
            "cloud_cover_mean_pct": round(float(cdf["cloud_cover"].mean()), 2),
        }
        city_rows.append(row)

    summary_df = pd.DataFrame(results)
    city_summary_df = pd.DataFrame(city_rows)
    flagged_df = (
        pd.concat(flagged_chunks, ignore_index=True)
        if flagged_chunks
        else pd.DataFrame(
            columns=[
                "city",
                "time",
                "check",
                "classification",
                "metric",
                "value",
                *NUMERIC_COLUMNS,
                "detail",
            ]
        )
    )

    invalid_failed = summary_df[
        (summary_df["classification"] == "invalid") & (summary_df["flagged_records"] > 0)
    ]
    suspicious_flagged = summary_df[
        (summary_df["classification"] == "suspicious") & (summary_df["flagged_records"] > 0)
    ]
    unusual_flagged = summary_df[
        (summary_df["classification"] == "unusual") & (summary_df["flagged_records"] > 0)
    ]

    overall_status = "PASS" if invalid_failed.empty else "FAIL"

    dataset_label = (
        str(data_file.relative_to(PROJECT_DIR)).replace("\\", "/")
        if data_file.resolve().is_relative_to(PROJECT_DIR.resolve())
        else str(data_file).replace("\\", "/")
    )

    report_payload: dict[str, Any] = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "dataset_path": dataset_label,
        "row_count": int(total_rows),
        "column_count": int(len(raw_df.columns)),
        "expected_rows_per_city": int(expected_hours_per_city),
        "overall_status": overall_status,
        "summary_counts": {
            "total_checks": int(len(summary_df)),
            "invalid_checks_failed": int(len(invalid_failed)),
            "invalid_records_flagged": int(invalid_failed["flagged_records"].sum()),
            "suspicious_checks_with_flags": int(len(suspicious_flagged)),
            "suspicious_records_flagged": int(suspicious_flagged["flagged_records"].sum()),
            "unusual_checks_with_flags": int(len(unusual_flagged)),
            "unusual_records_flagged": int(unusual_flagged["flagged_records"].sum()),
        },
        "checks": results,
        "cities": city_rows,
    }

    if save_outputs:
        PROCESSED_FOLDER.mkdir(parents=True, exist_ok=True)
        # utf-8-sig ensures symbols like °C display properly when opened directly in Excel 2021.
        summary_df.to_csv(SUMMARY_REPORT_FILE, index=False, encoding="utf-8-sig")
        flagged_df.to_csv(FLAGGED_RECORDS_FILE, index=False, encoding="utf-8-sig")
        city_summary_df.to_csv(CITY_SUMMARY_FILE, index=False, encoding="utf-8-sig")
        with open(JSON_REPORT_FILE, "w", encoding="utf-8") as f:
            json.dump(report_payload, f, indent=2, ensure_ascii=False)

    return {
        "overall_status": overall_status,
        "summary_df": summary_df,
        "flagged_df": flagged_df,
        "city_summary_df": city_summary_df,
        "report_payload": report_payload,
    }


def print_console_report(pipeline_output: dict[str, Any]) -> None:
    """Print a readable, structured summary to the terminal."""
    summary_df: pd.DataFrame = pipeline_output["summary_df"]
    city_summary_df: pd.DataFrame = pipeline_output["city_summary_df"]
    payload: dict[str, Any] = pipeline_output["report_payload"]
    counts = payload["summary_counts"]

    print("\n========== DATA QUALITY INVESTIGATION REPORT ==========")
    print(f"Dataset:        {payload['dataset_path']}")
    print(f"Shape:          {payload['row_count']:,} rows x {payload['column_count']} columns")
    print(f"Overall status: {payload['overall_status']}")
    print(
        f"Checks run:     {counts['total_checks']} "
        f"(invalid failed: {counts['invalid_checks_failed']}, "
        f"suspicious review: {counts['suspicious_checks_with_flags']}, "
        f"unusual review: {counts['unusual_checks_with_flags']})"
    )

    for classification, title in (
        ("invalid", "1. INVALID CHECKS (must be 0)"),
        ("suspicious", "2. SUSPICIOUS CHECKS (review domain / rounding)"),
        ("unusual", "3. STATISTICALLY UNUSUAL OBSERVATIONS (kept in dataset)"),
        ("info", "4. INFORMATIONAL BOUNDARY COUNTS (valid)"),
    ):
        print(f"\n--- {title} ---")
        subset = summary_df[summary_df["classification"] == classification]
        for _, row in subset.iterrows():
            print(
                f"  [{row['status']:<6}] {row['check']}: {row['flagged_records']:,} "
                f"({row['pct_of_dataset']:.4f}%)"
            )

    print("\n--- 5. PER-CITY COVERAGE & SUMMARY ---")
    display_cols = [
        "city",
        "rows",
        "missing_values",
        "irregular_intervals",
        "wind_dir_360_count",
        "temp_min_c",
        "temp_mean_c",
        "temp_max_c",
        "total_precipitation_mm",
        "wind_speed_max_kmh",
    ]
    print(city_summary_df[display_cols].to_string(index=False))

    print("\n--- 6. OUTPUT FILES WRITTEN ---")
    for path in (
        SUMMARY_REPORT_FILE,
        FLAGGED_RECORDS_FILE,
        CITY_SUMMARY_FILE,
        JSON_REPORT_FILE,
    ):
        print(f"  - {path}")
    print("\nNote: Raw files in data/raw/ and master dataset were NOT modified.")


def main() -> int:
    output = run_validation_pipeline(DATA_FILE, save_outputs=True)
    print_console_report(output)
    return 0 if output["overall_status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
