"""Unit tests for feature engineering and analytical datasets in build_analytics.py.

Uses only Python's standard library ``unittest`` plus ``pandas``/``numpy``.
Run from the project root:
    .\\.venv\\Scripts\\python.exe -m unittest python\\test_build_analytics.py -v
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

PYTHON_DIR = Path(__file__).resolve().parent
if str(PYTHON_DIR) not in sys.path:
    sys.path.insert(0, str(PYTHON_DIR))

import build_analytics as ba  # noqa: E402
from validate_data import EXPECTED_CITIES  # noqa: E402


def build_synthetic_weather() -> pd.DataFrame:
    """Build a small 4-city synthetic hourly dataset covering Jan, Apr, Jul, Nov."""
    records = []
    # Two years, representative day from each Indian meteorological season
    dates = [
        ("2024-01-06", 0.0, 20.0),   # Saturday, Winter
        ("2024-04-08", 0.5, 34.0),   # Monday, Pre-monsoon
        ("2024-07-07", 3.0, 28.0),   # Sunday, Monsoon
        ("2024-11-11", 0.0, 24.0),   # Monday, Post-monsoon
        ("2025-01-06", 0.2, 22.0),   # Monday, Winter
        ("2025-04-08", 0.0, 36.0),   # Tuesday, Pre-monsoon
        ("2025-07-07", 8.0, 27.0),   # Monday, Monsoon
        ("2025-11-11", 0.0, 23.0),   # Tuesday, Post-monsoon
    ]
    for city_idx, city in enumerate(EXPECTED_CITIES):
        for day_str, base_rain, base_temp in dates:
            for hour in range(3):
                # Put one calm wind row with arbitrary 270° bearing in Delhi
                is_calm = (city == "Delhi" and day_str == "2024-01-06" and hour == 0)
                wind_speed = 0.0 if is_calm else 10.0 + hour
                wind_dir = 270 if is_calm else (360 if hour == 0 else hour * 90)
                rain = base_rain if hour == 1 else 0.0
                temp = base_temp + city_idx + hour * 0.5
                records.append(
                    {
                        "city": city,
                        "time": f"{day_str}T{hour:02d}:00",
                        "temperature_2m": temp,
                        "relative_humidity_2m": 60 + hour * 10,
                        "dew_point_2m": temp - 5.0,
                        "precipitation": rain,
                        "wind_speed_10m": wind_speed,
                        "wind_direction_10m": wind_dir,
                        "cloud_cover": 50,
                    }
                )
    return pd.DataFrame(records)


class TestFeatureEngineering(unittest.TestCase):
    def test_date_features_and_weekend(self) -> None:
        df = pd.DataFrame(
            {
                "city": ["Delhi", "Delhi"],
                "time": ["2024-01-06T09:00", "2024-01-08T15:00"],  # Saturday, Monday
            }
        )
        out = ba.add_date_features(df)
        self.assertEqual(out.loc[0, "year"], 2024)
        self.assertEqual(out.loc[0, "month_number"], 1)
        self.assertEqual(out.loc[0, "month_name"], "January")
        self.assertEqual(out.loc[0, "quarter"], 1)
        self.assertEqual(out.loc[0, "day"], 6)
        self.assertEqual(out.loc[0, "weekday_name"], "Saturday")
        self.assertTrue(bool(out.loc[0, "is_weekend"]))

        self.assertEqual(out.loc[1, "weekday_name"], "Monday")
        self.assertFalse(bool(out.loc[1, "is_weekend"]))

    def test_indian_meteorological_seasons_all_months(self) -> None:
        expected = {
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
            12: "Winter",
        }
        df = pd.DataFrame(
            {
                "city": ["Mumbai"] * 12,
                "time": [f"2024-{m:02d}-15T12:00" for m in range(1, 13)],
            }
        )
        out = ba.add_date_features(df)
        for m, exp_season in expected.items():
            actual = out.loc[out["month_number"] == m, "season"].iloc[0]
            self.assertEqual(actual, exp_season, f"Month {m} mismatch")

    def test_rainfall_intensity_boundaries(self) -> None:
        precip = pd.Series([0.0, 0.1, 0.49, 0.5, 2.49, 2.5, 7.49, 7.5, 14.8])
        expected = [
            "No Rain",
            "Trace / Drizzle",
            "Trace / Drizzle",
            "Light",
            "Light",
            "Moderate",
            "Moderate",
            "Heavy",
            "Heavy",
        ]
        self.assertEqual(ba.classify_rainfall_intensity(precip).tolist(), expected)

    def test_wind_direction_compass_and_calm_handling(self) -> None:
        angles = pd.Series([0, 360, 22.4, 22.5, 67.5, 112.5, 157.5, 202.5, 247.5, 292.5, 337.5, 270])
        speeds = pd.Series([5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 5, 0.0])
        expected = ["N", "N", "N", "NE", "E", "SE", "S", "SW", "W", "NW", "N", "Calm"]
        self.assertEqual(ba.classify_wind_direction(angles, speeds).tolist(), expected)

    def test_humidity_categories_boundaries(self) -> None:
        rh = pd.Series([10, 29.9, 30, 49.9, 50, 69.9, 70, 84.9, 85, 100])
        expected = [
            "Very Dry",
            "Very Dry",
            "Dry",
            "Dry",
            "Moderate",
            "Moderate",
            "Humid",
            "Humid",
            "Very Humid",
            "Very Humid",
        ]
        self.assertEqual(ba.classify_humidity(rh).tolist(), expected)

    def test_precipitation_is_summed_not_averaged(self) -> None:
        df = build_synthetic_weather()
        # Delhi 2025-07-07 has 3 hours: 0.0, 8.0, 0.0 -> SUM must be 8.0 (NOT mean 2.67!)
        hourly = ba.enrich_hourly_data(df)
        daily = ba.build_daily_summary(hourly)
        monthly = ba.build_monthly_summary(hourly, daily)

        delhi_day = daily[(daily["city"] == "Delhi") & (daily["date"] == "2025-07-07")]
        self.assertAlmostEqual(float(delhi_day["total_precipitation_mm"].iloc[0]), 8.0, places=6)

        delhi_month = monthly[(monthly["city"] == "Delhi") & (monthly["year_month"] == "2025-07")]
        self.assertAlmostEqual(float(delhi_month["total_precipitation_mm"].iloc[0]), 8.0, places=6)

    def test_temperature_anomaly_and_baseline(self) -> None:
        df = build_synthetic_weather()
        hourly = ba.enrich_hourly_data(df)

        # Within every (city, month_number) group, mean anomaly must be 0
        group_means = hourly.groupby(["city", "month_number"])["temp_anomaly_c"].mean()
        self.assertTrue(np.allclose(group_means.values, 0.0, atol=1e-9))

        # Manual check for Delhi January:
        # 2024-01-06 temps: 20.0, 20.5, 21.0 (mean 20.5)
        # 2025-01-06 temps: 22.0, 22.5, 23.0 (mean 22.5)
        # Baseline across both years: 21.5 -> 2024-01-06T00:00 anomaly = -1.5
        row = hourly[(hourly["city"] == "Delhi") & (hourly["time"] == "2024-01-06T00:00")].iloc[0]
        self.assertAlmostEqual(float(row["temp_monthly_baseline_c"]), 21.5, places=6)
        self.assertAlmostEqual(float(row["temp_anomaly_c"]), -1.5, places=6)

    def test_full_pipeline_synthetic_coverage_and_validation(self) -> None:
        df = build_synthetic_weather()
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / "synthetic.csv"
            df.to_csv(csv_path, index=False)
            output = ba.run_analytics_pipeline(
                data_file=csv_path,
                save_outputs=False,
                expect_full_calendar=False,
            )

        self.assertEqual(output["overall_status"], "PASS")
        self.assertEqual(set(output["city_df"]["city"]), set(EXPECTED_CITIES))
        self.assertEqual(len(output["hourly_df"]), len(df))

        # Confirm Calm row appears in wind distribution with NaN pct_of_non_calm_hours
        wind_dist = output["wind_dist_df"]
        calm_row = wind_dist[
            (wind_dist["city"] == "Delhi") & (wind_dist["wind_direction_compass"] == "Calm")
        ]
        self.assertEqual(len(calm_row), 1)
        self.assertEqual(int(calm_row["hours_count"].iloc[0]), 1)
        self.assertTrue(pd.isna(calm_row["pct_of_non_calm_hours"].iloc[0]))


if __name__ == "__main__":
    unittest.main()
