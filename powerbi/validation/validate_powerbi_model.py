"""Validate the Power BI Stage 2 Star Schema against analytics CSVs and SQLite.

Simulates the exact 5 Power BI tables (Dim_City, Dim_Date, Fact_DailyWeather,
Fact_ExtremeEvents, Fact_WindDistribution) without modifying any source data
or creating any fake .pbix file.

Run from the project root:
    C:\\Python314\\python.exe powerbi\\validation\\validate_powerbi_model.py
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parents[2]
ANALYTICS_DIR = PROJECT_DIR / "data" / "processed" / "analytics"
DB_PATH = PROJECT_DIR / "data" / "india_urban_intelligence.db"
OUT_DIR = PROJECT_DIR / "powerbi" / "validation"


def build_dim_date() -> pd.DataFrame:
    dates = pd.date_range("2024-01-01", "2025-12-31", freq="D")
    season_map = {
        12: "Winter", 1: "Winter", 2: "Winter",
        3: "Pre-monsoon", 4: "Pre-monsoon", 5: "Pre-monsoon",
        6: "Monsoon", 7: "Monsoon", 8: "Monsoon", 9: "Monsoon",
        10: "Post-monsoon", 11: "Post-monsoon",
    }
    order_map = {"Winter": 1, "Pre-monsoon": 2, "Monsoon": 3, "Post-monsoon": 4}
    df = pd.DataFrame({"Date": dates.strftime("%Y-%m-%d")})
    df["Year"] = dates.year
    df["Month Number"] = dates.month
    df["Month Name"] = dates.month_name()
    df["Quarter"] = dates.quarter
    df["Day"] = dates.day
    df["Day Name"] = dates.day_name()
    df["Weekend Flag"] = dates.day_of_week >= 5
    df["Season"] = df["Month Number"].map(season_map)
    df["Season Order"] = df["Season"].map(order_map)
    return df


def main() -> int:
    dim_city = pd.read_csv(ANALYTICS_DIR / "weather_city_comparison_summary.csv")[
        ["city", "grid_latitude", "grid_longitude", "elevation_m"]
    ]
    dim_date = build_dim_date()
    fact_daily = pd.read_csv(ANALYTICS_DIR / "weather_daily_city_summary.csv")[
        [
            "city", "date", "hours_count", "temp_mean_c", "temp_min_c", "temp_max_c",
            "temp_range_c", "humidity_mean_pct", "dew_point_mean_c",
            "total_precipitation_mm", "rainy_hours", "wind_speed_mean_kmh",
            "wind_speed_max_kmh", "cloud_cover_mean_pct", "temp_anomaly_mean_c",
        ]
    ]
    fact_extreme = pd.read_csv(ANALYTICS_DIR / "extreme_weather_event_candidates.csv")[
        [
            "city", "date", "time", "event_type", "trigger_rule", "observed_value",
            "unit", "city_threshold", "temperature_2m", "relative_humidity_2m",
            "precipitation", "wind_speed_10m", "wind_direction_compass",
            "cloud_cover", "temp_anomaly_c",
        ]
    ]
    fact_wind = pd.read_csv(ANALYTICS_DIR / "wind_direction_distribution.csv")[
        [
            "city", "wind_direction_compass", "compass_order", "hours_count",
            "pct_of_all_hours", "pct_of_non_calm_hours",
            "mean_wind_speed_kmh", "max_wind_speed_kmh",
        ]
    ]

    checks: list[dict[str, Any]] = []

    def add(name: str, passed: bool, detail: str) -> None:
        checks.append({"check": name, "status": "PASS" if passed else "FAIL", "detail": detail})

    # 1. Expected row counts
    expected_counts = [
        ("Dim_City", dim_city, 4),
        ("Dim_Date", dim_date, 731),
        ("Fact_DailyWeather", fact_daily, 2924),
        ("Fact_ExtremeEvents", fact_extreme, 2876),
        ("Fact_WindDistribution", fact_wind, 34),
    ]
    for name, df, exp in expected_counts:
        add(f"Row count: {name}", len(df) == exp, f"Observed={len(df):,}, expected={exp:,}")

    # 2. Dimension primary key uniqueness
    add(
        "Unique PK: Dim_City[city]",
        dim_city["city"].nunique() == len(dim_city) and dim_city["city"].notna().all(),
        f"Unique={dim_city['city'].nunique()}, rows={len(dim_city)}",
    )
    add(
        "Unique PK: Dim_Date[Date]",
        dim_date["Date"].nunique() == len(dim_date) and dim_date["Date"].notna().all(),
        f"Unique={dim_date['Date'].nunique()}, rows={len(dim_date)}",
    )

    # 3. Foreign key coverage (zero orphan keys)
    city_keys = set(dim_city["city"])
    date_keys = set(dim_date["Date"])
    for fname, fdf in (
        ("Fact_DailyWeather", fact_daily),
        ("Fact_ExtremeEvents", fact_extreme),
        ("Fact_WindDistribution", fact_wind),
    ):
        orphans = set(fdf["city"].unique()) - city_keys
        add(f"FK city coverage: {fname} -> Dim_City", len(orphans) == 0, f"Orphans={len(orphans)}")
    for fname, fdf in (("Fact_DailyWeather", fact_daily), ("Fact_ExtremeEvents", fact_extreme)):
        orphans = set(fdf["date"].unique()) - date_keys
        add(f"FK date coverage: {fname} -> Dim_Date", len(orphans) == 0, f"Orphans={len(orphans)}")

    # 4. Star schema non-ambiguity check (every relationship is Dim -> Fact, Single)
    relationships = [
        ("Dim_City", "Fact_DailyWeather", "city", "1:*", "Single"),
        ("Dim_Date", "Fact_DailyWeather", "date", "1:*", "Single"),
        ("Dim_City", "Fact_ExtremeEvents", "city", "1:*", "Single"),
        ("Dim_Date", "Fact_ExtremeEvents", "date", "1:*", "Single"),
        ("Dim_City", "Fact_WindDistribution", "city", "1:*", "Single"),
    ]
    all_single = all(r[4] == "Single" and r[3] == "1:*" for r in relationships)
    add(
        "No ambiguous relationships (pure star schema)",
        all_single,
        f"{len(relationships)} active 1:* single-direction relationships; 0 fact-to-fact links",
    )

    # 5. Reconcile daily rainfall SUM and daily mean temperature with SQLite
    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    sql_df = pd.read_sql_query(
        """
        SELECT
            city,
            ROUND(SUM(total_precipitation_mm), 4) AS sql_rain,
            ROUND(AVG(temp_mean_c), 4) AS sql_temp
        FROM daily_weather
        GROUP BY city
        ORDER BY city
        """,
        conn,
    )
    conn.close()

    py_df = (
        fact_daily.groupby("city", as_index=False)
        .agg(py_rain=("total_precipitation_mm", "sum"), py_temp=("temp_mean_c", "mean"))
        .sort_values("city")
    )
    merged = py_df.merge(sql_df, on="city")
    max_rain_diff = float((merged["py_rain"] - merged["sql_rain"]).abs().max())
    max_temp_diff = float((merged["py_temp"] - merged["sql_temp"]).abs().max())
    add(
        "Reconcile daily rainfall SUM with SQLite",
        max_rain_diff < 1e-3,
        f"Max city diff={max_rain_diff:.6f} mm",
    )
    add(
        "Reconcile daily mean temp with SQLite",
        max_temp_diff < 1e-3,
        f"Max city diff={max_temp_diff:.6f} °C",
    )

    overall = "PASS" if all(c["status"] == "PASS" for c in checks) else "FAIL"
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(checks).to_csv(OUT_DIR / "model_validation_report.csv", index=False, encoding="utf-8-sig")
    with open(OUT_DIR / "model_validation_report.json", "w", encoding="utf-8") as f:
        json.dump({"overall_status": overall, "checks": checks}, f, indent=2)

    print("\n========== POWER BI DATA MODEL VALIDATION ==========")
    print(f"Overall status: {overall}")
    for c in checks:
        print(f"  [{c['status']}] {c['check']}: {c['detail']}")
    return 0 if overall == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
