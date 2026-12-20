// ============================================================================
// Query: Fact_ExtremeEvents
// Source: data/processed/analytics/extreme_weather_event_candidates.csv
// Grain: 1 row per (city, time, event_type) — 2,876 rows (hourly extreme events!)
// Foreign Keys: city -> Dim_City[city], date -> Dim_Date[Date]
// Note: Multiple events can occur on the same city-date.
// ============================================================================
let
    Source = Csv.Document(
        File.Contents("C:\projects\india-urban-intelligence\data\processed\analytics\extreme_weather_event_candidates.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    SelectedColumns = Table.SelectColumns(
        PromotedHeaders,
        {
            "city",
            "date",
            "time",
            "event_type",
            "trigger_rule",
            "observed_value",
            "unit",
            "city_threshold",
            "temperature_2m",
            "relative_humidity_2m",
            "precipitation",
            "wind_speed_10m",
            "wind_direction_compass",
            "cloud_cover",
            "temp_anomaly_c"
        }
    ),
    ChangedTypes = Table.TransformColumnTypes(
        SelectedColumns,
        {
            {"city", type text},
            {"date", type date},
            {"time", type text},
            {"event_type", type text},
            {"trigger_rule", type text},
            {"observed_value", type number},
            {"unit", type text},
            {"city_threshold", type number},
            {"temperature_2m", type number},
            {"relative_humidity_2m", Int64.Type},
            {"precipitation", type number},
            {"wind_speed_10m", type number},
            {"wind_direction_compass", type text},
            {"cloud_cover", Int64.Type},
            {"temp_anomaly_c", type number}
        },
        "en-US"
    )
in
    ChangedTypes
