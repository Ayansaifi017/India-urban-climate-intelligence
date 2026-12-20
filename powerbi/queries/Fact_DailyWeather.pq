// ============================================================================
// Query: Fact_DailyWeather
// Source: data/processed/analytics/weather_daily_city_summary.csv
// Grain: 1 row per (city, date) — 2,924 rows (daily measurements aggregated from hourly ERA5)
// Foreign Keys: city -> Dim_City[city], date -> Dim_Date[Date]
// ============================================================================
let
    Source = Csv.Document(
        File.Contents("C:\projects\india-urban-intelligence\data\processed\analytics\weather_daily_city_summary.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    SelectedColumns = Table.SelectColumns(
        PromotedHeaders,
        {
            "city",
            "date",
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
            "temp_anomaly_mean_c"
        }
    ),
    ChangedTypes = Table.TransformColumnTypes(
        SelectedColumns,
        {
            {"city", type text},
            {"date", type date},
            {"hours_count", Int64.Type},
            {"temp_mean_c", type number},
            {"temp_min_c", type number},
            {"temp_max_c", type number},
            {"temp_range_c", type number},
            {"humidity_mean_pct", type number},
            {"dew_point_mean_c", type number},
            {"total_precipitation_mm", type number},
            {"rainy_hours", Int64.Type},
            {"wind_speed_mean_kmh", type number},
            {"wind_speed_max_kmh", type number},
            {"cloud_cover_mean_pct", type number},
            {"temp_anomaly_mean_c", type number}
        },
        "en-US"
    )
in
    ChangedTypes
