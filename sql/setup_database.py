"""Repeatable SQLite database builder and QA validator.

Creates ``data/india_urban_intelligence.db`` from ``sql/schema.sql`` and
imports all 7 processed analytical CSVs from ``data/processed/analytics/``.
Never modifies any source CSV files or raw data.

Run from the project root:
    .\\.venv\\Scripts\\python.exe sql\\setup_database.py
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parents[1]
SQL_DIR = PROJECT_DIR / "sql"
ANALYTICS_DIR = PROJECT_DIR / "data" / "processed" / "analytics"
SCHEMA_FILE = SQL_DIR / "schema.sql"
DB_PATH = PROJECT_DIR / "data" / "india_urban_intelligence.db"

# Import parent table (city_comparison) first so foreign-key checks pass.
TABLE_SOURCES: list[tuple[str, str, list[str]]] = [
    ("city_comparison", "weather_city_comparison_summary.csv", ["city"]),
    ("hourly_weather", "weather_hourly_enriched.csv", ["city", "time"]),
    ("daily_weather", "weather_daily_city_summary.csv", ["city", "date"]),
    ("monthly_weather", "weather_monthly_city_summary.csv", ["city", "year_month"]),
    ("seasonal_weather", "weather_seasonal_city_summary.csv", ["city", "season"]),
    ("extreme_weather_events", "extreme_weather_event_candidates.csv", ["city", "time", "event_type"]),
    ("wind_direction_distribution", "wind_direction_distribution.csv", ["city", "wind_direction_compass"]),
]

BOOL_COLUMNS = ("is_weekend", "is_rainy_hour", "is_calm_wind")


def load_csv_for_sqlite(csv_path: Path) -> pd.DataFrame:
    """Read a CSV and convert boolean columns to SQLite integers (0/1)."""
    df = pd.read_csv(csv_path)
    for col in BOOL_COLUMNS:
        if col in df.columns:
            df[col] = df[col].astype(int)
    return df


def build_database(db_path: Path = DB_PATH) -> dict[str, Any]:
    """Create schema, import all 7 analytical tables, and run QA checks."""
    if not SCHEMA_FILE.exists():
        raise FileNotFoundError(f"Schema file not found: {SCHEMA_FILE}")

    db_path.parent.mkdir(parents=True, exist_ok=True)
    schema_sql = SCHEMA_FILE.read_text(encoding="utf-8")

    conn = sqlite3.connect(db_path)
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.executescript(schema_sql)

        source_counts: dict[str, int] = {}
        db_counts: dict[str, int] = {}
        qa_results: list[dict[str, Any]] = []

        for table_name, csv_name, pk_cols in TABLE_SOURCES:
            csv_path = ANALYTICS_DIR / csv_name
            if not csv_path.exists():
                raise FileNotFoundError(f"Analytics CSV not found: {csv_path}")

            df = load_csv_for_sqlite(csv_path)
            source_counts[table_name] = len(df)
            df.to_sql(table_name, conn, if_exists="append", index=False)

            row_count = int(conn.execute(f"SELECT COUNT(*) FROM {table_name}").fetchone()[0])
            db_counts[table_name] = row_count

            # 1. Row count check
            qa_results.append(
                {
                    "check": f"Row count: {table_name}",
                    "status": "PASS" if row_count == len(df) else "FAIL",
                    "detail": f"DB={row_count:,}, CSV={len(df):,}",
                }
            )

            # 2. Primary key duplicate check
            pk_expr = ", ".join(pk_cols)
            dup_count = int(
                conn.execute(
                    f"SELECT COUNT(*) FROM ("
                    f"SELECT {pk_expr}, COUNT(*) AS c FROM {table_name} "
                    f"GROUP BY {pk_expr} HAVING c > 1)"
                ).fetchone()[0]
            )
            qa_results.append(
                {
                    "check": f"Unique PK ({pk_expr}): {table_name}",
                    "status": "PASS" if dup_count == 0 else "FAIL",
                    "detail": f"Duplicate key groups={dup_count}",
                }
            )

        # 3. Foreign key integrity check
        fk_errors = conn.execute("PRAGMA foreign_key_check;").fetchall()
        qa_results.append(
            {
                "check": "Foreign key integrity (PRAGMA foreign_key_check)",
                "status": "PASS" if len(fk_errors) == 0 else "FAIL",
                "detail": f"Violations={len(fk_errors)}",
            }
        )

        # 4. NULL check on wind_direction_distribution.pct_of_non_calm_hours
        bad_wind_nulls = int(
            conn.execute(
                "SELECT COUNT(*) FROM wind_direction_distribution "
                "WHERE wind_direction_compass != 'Calm' AND pct_of_non_calm_hours IS NULL"
            ).fetchone()[0]
        )
        calm_nulls = int(
            conn.execute(
                "SELECT COUNT(*) FROM wind_direction_distribution "
                "WHERE wind_direction_compass = 'Calm' AND pct_of_non_calm_hours IS NULL"
            ).fetchone()[0]
        )
        qa_results.append(
            {
                "check": "Expected NULL handling in wind_direction_distribution",
                "status": "PASS" if bad_wind_nulls == 0 else "FAIL",
                "detail": f"Calm NULLs={calm_nulls} (expected), non-Calm NULLs={bad_wind_nulls}",
            }
        )

        # 5. Aggregate reconciliation: daily/monthly/seasonal SUM(precip) vs city_comparison
        for tbl in ("daily_weather", "monthly_weather", "seasonal_weather"):
            max_diff = float(
                conn.execute(
                    f"""
                    SELECT MAX(ABS(a.total_p - c.total_precipitation_mm))
                    FROM (
                        SELECT city, SUM(total_precipitation_mm) AS total_p
                        FROM {tbl}
                        GROUP BY city
                    ) a
                    JOIN city_comparison c ON a.city = c.city
                    """
                ).fetchone()[0]
            )
            qa_results.append(
                {
                    "check": f"Precipitation SUM reconciliation: {tbl} vs city_comparison",
                    "status": "PASS" if max_diff < 0.05 else "FAIL",
                    "detail": f"Max city diff={max_diff:.4f} mm (CSV rounded to 2 dp)",
                }
            )

        conn.commit()
    finally:
        conn.close()

    overall = "PASS" if all(r["status"] == "PASS" for r in qa_results) else "FAIL"
    return {
        "db_path": db_path,
        "overall_status": overall,
        "db_counts": db_counts,
        "source_counts": source_counts,
        "qa_results": qa_results,
    }


def main() -> int:
    result = build_database(DB_PATH)
    print("\n========== SQLITE DATABASE SETUP REPORT ==========")
    print(f"Database:       {result['db_path']}")
    print(f"Overall status: {result['overall_status']}")
    print("\n--- IMPORTED TABLES ---")
    for table, count in result["db_counts"].items():
        print(f"  - {table:<30} {count:>7,} rows")
    print("\n--- QA VALIDATION CHECKS ---")
    for item in result["qa_results"]:
        print(f"  [{item['status']}] {item['check']}: {item['detail']}")
    return 0 if result["overall_status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
