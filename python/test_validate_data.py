"""Unit tests for the data quality validation rules in validate_data.py.

Uses only Python's standard library ``unittest`` plus ``pandas`` so no extra
packages are required. Run from the project root:
    .\\.venv\\Scripts\\python.exe -m unittest python\\test_validate_data.py -v
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

PYTHON_DIR = Path(__file__).resolve().parent
if str(PYTHON_DIR) not in sys.path:
    sys.path.insert(0, str(PYTHON_DIR))

import validate_data as vd  # noqa: E402


def build_valid_sample(rows_per_city: int = 4) -> pd.DataFrame:
    """Create a tiny valid multi-city hourly DataFrame."""
    times = pd.date_range("2024-01-01 00:00", periods=rows_per_city, freq="h")
    records = []
    for city in vd.EXPECTED_CITIES:
        for i, ts in enumerate(times):
            records.append(
                {
                    "city": city,
                    "time": ts.strftime("%Y-%m-%dT%H:%M"),
                    "temperature_2m": 25.0 + i * 0.5,
                    "relative_humidity_2m": 60,
                    "dew_point_2m": 16.7 + i * 0.4,
                    "precipitation": 0.0,
                    "wind_speed_10m": 8.0,
                    "wind_direction_10m": 180,
                    "cloud_cover": 20,
                }
            )
    return pd.DataFrame(records)


def get_check(output: dict, check_name: str) -> dict:
    """Look up a single check row from pipeline output."""
    summary = output["summary_df"]
    match = summary[summary["check"] == check_name]
    if match.empty:
        raise AssertionError(f"Check not found: {check_name}")
    return match.iloc[0].to_dict()


class TestValidateDataRules(unittest.TestCase):
    def run_on_df(self, df: pd.DataFrame) -> dict:
        with tempfile.TemporaryDirectory() as tmp:
            csv_path = Path(tmp) / "sample.csv"
            df.to_csv(csv_path, index=False)
            return vd.run_validation_pipeline(data_file=csv_path, save_outputs=False)

    def test_wind_direction_boundaries(self) -> None:
        df = build_valid_sample(rows_per_city=4)
        # Valid boundary values: 0° and 360° (both represent North)
        df.loc[0, "wind_direction_10m"] = 0
        df.loc[1, "wind_direction_10m"] = 360
        # Invalid values: -1° and 361°
        df.loc[2, "wind_direction_10m"] = -1
        df.loc[3, "wind_direction_10m"] = 361

        output = self.run_on_df(df)
        wind_check = get_check(output, "Invalid wind direction")
        eq_360 = get_check(output, "Wind direction exactly 360° (North)")
        eq_0 = get_check(output, "Wind direction exactly 0° (North)")

        self.assertEqual(wind_check["classification"], "invalid")
        self.assertEqual(wind_check["flagged_records"], 2)
        self.assertEqual(wind_check["status"], "FAIL")
        self.assertEqual(eq_360["classification"], "info")
        self.assertEqual(eq_360["flagged_records"], 1)
        self.assertEqual(eq_0["flagged_records"], 1)

    def test_negative_precip_and_wind_flagged_invalid(self) -> None:
        df = build_valid_sample()
        df.loc[0, "precipitation"] = -0.2
        df.loc[1, "wind_speed_10m"] = -1.5

        output = self.run_on_df(df)
        self.assertEqual(get_check(output, "Negative precipitation")["flagged_records"], 1)
        self.assertEqual(get_check(output, "Negative wind speed")["flagged_records"], 1)

    def test_dew_point_above_temperature_flagged_invalid(self) -> None:
        df = build_valid_sample()
        df.loc[0, "temperature_2m"] = 20.0
        df.loc[0, "dew_point_2m"] = 21.0

        output = self.run_on_df(df)
        check = get_check(output, "Dew point above temperature")
        self.assertEqual(check["classification"], "invalid")
        self.assertEqual(check["flagged_records"], 1)

    def test_missing_values_duplicates_and_bad_timestamp(self) -> None:
        df = build_valid_sample()
        df.loc[0, "temperature_2m"] = None
        df.loc[1, "time"] = "not-a-timestamp"
        df = pd.concat([df, df.iloc[[2]]], ignore_index=True)

        output = self.run_on_df(df)
        self.assertGreaterEqual(get_check(output, "Missing values (all columns)")["flagged_records"], 1)
        self.assertEqual(get_check(output, "Invalid or unparseable timestamps")["flagged_records"], 1)
        self.assertEqual(get_check(output, "Duplicate city-hour records")["flagged_records"], 1)

    def test_unexpected_city_and_date_range(self) -> None:
        df = build_valid_sample()
        df.loc[0, "city"] = "Pune"
        df.loc[1, "time"] = "2023-12-31T23:00"

        output = self.run_on_df(df)
        self.assertEqual(get_check(output, "Unexpected city names")["flagged_records"], 1)
        self.assertEqual(
            get_check(output, "Timestamps outside expected date range")["flagged_records"], 1
        )

    def test_irregular_hourly_interval(self) -> None:
        df = build_valid_sample(rows_per_city=4)
        # Shift one timestamp by +2h to create a gap
        df.loc[3, "time"] = "2024-01-01T05:00"

        output = self.run_on_df(df)
        self.assertEqual(get_check(output, "Irregular hourly intervals")["flagged_records"], 1)

    def test_non_numeric_string_in_numeric_column(self) -> None:
        df = build_valid_sample()
        df["temperature_2m"] = df["temperature_2m"].astype(object)
        df.loc[0, "temperature_2m"] = "abc"

        output = self.run_on_df(df)
        self.assertEqual(get_check(output, "Numeric columns valid numeric dtype")["flagged_records"], 1)

    def test_suspicious_rounding_and_clear_sky_rain(self) -> None:
        df = build_valid_sample()
        df.loc[0, "temperature_2m"] = 20.0
        df.loc[0, "dew_point_2m"] = 19.9
        df.loc[0, "relative_humidity_2m"] = 100
        df.loc[1, "precipitation"] = 0.5
        df.loc[1, "cloud_cover"] = 0

        output = self.run_on_df(df)
        rh_check = get_check(output, "RH = 100% while dew point < temperature")
        rain_check = get_check(output, "Precipitation > 0 mm with 0% cloud cover")

        self.assertEqual(rh_check["classification"], "suspicious")
        self.assertEqual(rh_check["flagged_records"], 1)
        self.assertEqual(rain_check["classification"], "suspicious")
        self.assertEqual(rain_check["flagged_records"], 1)


if __name__ == "__main__":
    unittest.main()
