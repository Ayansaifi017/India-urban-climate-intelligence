// ============================================================================
// Query: Fact_WindDistribution
// Source: data/processed/analytics/wind_direction_distribution.csv
// Grain: 1 row per (city, wind_direction_compass) — 34 rows (2024–2025 summary)
// Foreign Key: city -> Dim_City[city]
// Note: pct_of_non_calm_hours is intentionally NULL for 'Calm' rows.
// ============================================================================
let
    Source = Csv.Document(
        File.Contents("C:\projects\india-urban-intelligence\data\processed\analytics\wind_direction_distribution.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    SelectedColumns = Table.SelectColumns(
        PromotedHeaders,
        {
            "city",
            "wind_direction_compass",
            "compass_order",
            "hours_count",
            "pct_of_all_hours",
            "pct_of_non_calm_hours",
            "mean_wind_speed_kmh",
            "max_wind_speed_kmh"
        }
    ),
    ChangedTypes = Table.TransformColumnTypes(
        SelectedColumns,
        {
            {"city", type text},
            {"wind_direction_compass", type text},
            {"compass_order", Int64.Type},
            {"hours_count", Int64.Type},
            {"pct_of_all_hours", type number},
            {"pct_of_non_calm_hours", type number},
            {"mean_wind_speed_kmh", type number},
            {"max_wind_speed_kmh", type number}
        },
        "en-US"
    )
in
    ChangedTypes
