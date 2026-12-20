
import requests
import pandas as pd
import json
from pathlib import Path

# 1. API endpoint
url = "https://archive-api.open-meteo.com/v1/archive"

# 2. Request parameters
params = {
    "latitude": 28.6139,
    "longitude": 77.2090,
    "start_date": "2025-01-01",
    "end_date": "2025-01-07",
    "hourly": (
        "temperature_2m,"
        "relative_humidity_2m,"
        "dew_point_2m,"
        "precipitation,"
        "wind_speed_10m,"
        "wind_direction_10m,"
        "cloud_cover"
    ),
    "models": "era5",
    "timezone": "Asia/Kolkata",
    "temperature_unit": "celsius",
    "wind_speed_unit": "kmh",
    "precipitation_unit": "mm"
}

# 3. Send API request
response = requests.get(
    url,
    params=params,
    timeout=30
)

# 4. Check whether request succeeded
response.raise_for_status()

# 5. Convert response into JSON
data = response.json()

# 6. Preserve original API response
raw_folder = Path("data/raw")
raw_folder.mkdir(parents=True, exist_ok=True)

with open(raw_folder / "delhi_test.json", "w") as file:
    json.dump(data, file, indent=4)

# 7. Convert hourly data into a DataFrame
df = pd.DataFrame(data["hourly"])

# 8. Add city information
df.insert(0, "city", "Delhi")

# 9. Save tabular data
df.to_csv(
    raw_folder / "delhi_test.csv",
    index=False
)

# 10. Basic inspection
print("\nREQUEST SUCCESSFUL")
print("City:", "Delhi")
print("Returned grid latitude:", data["latitude"])
print("Returned grid longitude:", data["longitude"])
print("Timezone:", data["timezone"])

print("\nDATASET SHAPE:")
print(df.shape)

print("\nFIRST FIVE RECORDS:")
print(df.head())

print("\nMISSING VALUES:")
print(df.isna().sum())

print("\nDUPLICATE TIMESTAMPS:")
print(df["time"].duplicated().sum())

print("\nUNITS:")
print(data["hourly_units"])

print("\nFILES SAVED SUCCESSFULLY")
print("\n--- VALIDATION REPORT ---")

print("Dataset shape:", df.shape)

print("\nMissing values:")
print(df.isna().sum())

print("\nDuplicate timestamps:")
print(df["time"].duplicated().sum())

print("\nFirst timestamp:", df["time"].iloc[0])
print("Last timestamp:", df["time"].iloc[-1])

print("\nJSON exists:", (raw_folder / "delhi_test.json").exists())
print("CSV exists:", (raw_folder / "delhi_test.csv").exists())