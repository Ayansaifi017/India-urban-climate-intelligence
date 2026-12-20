
import requests
import pandas as pd
import json
import time

from pathlib import Path
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


# 1. SETTINGS

BASE_URL = "https://archive-api.open-meteo.com/v1/archive"

START_DATE = "2024-01-01"
END_DATE = "2025-12-31"

EXPECTED_ROWS = 17544

CITIES = {
    "Delhi": (28.6139, 77.2090),
    "Mumbai": (19.0760, 72.8777),
    "Bengaluru": (12.9716, 77.5946),
    "Kolkata": (22.5726, 88.3639)
}

HOURLY_VARIABLES = (
    "temperature_2m,"
    "relative_humidity_2m,"
    "dew_point_2m,"
    "precipitation,"
    "wind_speed_10m,"
    "wind_direction_10m,"
    "cloud_cover"
)

PROJECT_DIR = Path(__file__).resolve().parents[1]

RAW_FOLDER = PROJECT_DIR / "data" / "raw"
PROCESSED_FOLDER = PROJECT_DIR / "data" / "processed"

RAW_FOLDER.mkdir(parents=True, exist_ok=True)
PROCESSED_FOLDER.mkdir(parents=True, exist_ok=True)


# 2. RETRY CONFIGURATION

session = requests.Session()

retry_strategy = Retry(
    total=5,
    connect=5,
    read=5,
    status=5,
    backoff_factor=2,
    status_forcelist=[429, 500, 502, 503, 504],
    allowed_methods=["GET"]
)

adapter = HTTPAdapter(max_retries=retry_strategy)

session.mount("https://", adapter)


# 3. CHECK EXISTING DATA

def is_complete(csv_path, json_path):

    if not csv_path.exists() or not json_path.exists():
        return False

    try:
        df = pd.read_csv(csv_path)

        with open(json_path, "r", encoding="utf-8") as file:
            json.load(file)

        return (
            len(df) == EXPECTED_ROWS
            and df["time"].iloc[0] == "2024-01-01T00:00"
            and df["time"].iloc[-1] == "2025-12-31T23:00"
            and df["time"].duplicated().sum() == 0
        )

    except (ValueError, KeyError, OSError, json.JSONDecodeError):
        return False


# 4. EXTRACT ONE CITY

def extract_city_data(city, coordinates):

    latitude, longitude = coordinates

    json_path = RAW_FOLDER / f"{city.lower()}_weather.json"
    csv_path = RAW_FOLDER / f"{city.lower()}_weather.csv"

    if is_complete(csv_path, json_path):

        print(f"\n{city}: Existing data is valid. Reusing it.")

        return pd.read_csv(csv_path)

    params = {
        "latitude": latitude,
        "longitude": longitude,
        "start_date": START_DATE,
        "end_date": END_DATE,
        "hourly": HOURLY_VARIABLES,
        "models": "era5",
        "timezone": "Asia/Kolkata",
        "temperature_unit": "celsius",
        "wind_speed_unit": "kmh",
        "precipitation_unit": "mm"
    }

    print(f"\nExtracting {city}...")

    response = session.get(
        BASE_URL,
        params=params,
        timeout=120
    )

    response.raise_for_status()

    data = response.json()

    df = pd.DataFrame(data["hourly"])
    df.insert(0, "city", city)

    if len(df) != EXPECTED_ROWS:
        raise ValueError(
            f"{city}: Expected {EXPECTED_ROWS} rows, got {len(df)}"
        )

    # Save raw JSON and individual CSV.

    with open(json_path, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)

    df.to_csv(csv_path, index=False)

    print(f"{city}: {len(df):,} rows saved.")
    print("Returned grid:", data["latitude"], data["longitude"])

    return df


# 5. PROCESS ALL CITIES

city_dataframes = []
failed_cities = []

for city, coordinates in CITIES.items():

    try:
        city_df = extract_city_data(city, coordinates)
        city_dataframes.append(city_df)

    except requests.exceptions.RequestException as error:
        print(f"\nNETWORK ERROR for {city}: {error}")
        failed_cities.append(city)

    except (ValueError, KeyError, OSError) as error:
        print(f"\nDATA ERROR for {city}: {error}")
        failed_cities.append(city)

    time.sleep(2)


# 6. CREATE MASTER DATASET ONLY IF ALL CITIES SUCCEED

print("\n========== EXTRACTION SUMMARY ==========")

if failed_cities:
    print("Failed cities:", failed_cities)
    print("Master dataset not created or updated.")
    print("Run the script again after the connection issue is resolved.")

else:

    master_df = pd.concat(
        city_dataframes,
        ignore_index=True
    )

    master_path = (
        PROCESSED_FOLDER / "india_urban_weather.csv"
    )

    master_df.to_csv(master_path, index=False)

    print("\n========== VALIDATION REPORT ==========")

    print("Dataset shape:", master_df.shape)

    print("\nRows per city:")
    print(master_df["city"].value_counts())

    print("\nMissing values:")
    print(master_df.isna().sum())

    print(
        "\nDuplicate city-hour records:",
        master_df.duplicated(
            subset=["city", "time"]
        ).sum()
    )

    print("\nFirst timestamp:", master_df["time"].min())
    print("Last timestamp:", master_df["time"].max())

    print("\nMASTER DATASET SAVED:", master_path)
    print("\nEXTRACTION COMPLETED SUCCESSFULLY.")
