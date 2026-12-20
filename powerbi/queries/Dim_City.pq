// ============================================================================
// Query: Dim_City
// Source: data/processed/analytics/weather_city_comparison_summary.csv
// Purpose: Clean city dimension (4 rows) — metadata only, no pre-aggregated KPIs
// Primary Key: city
// ============================================================================
let
    Source = Csv.Document(
        File.Contents("C:\projects\india-urban-intelligence\data\processed\analytics\weather_city_comparison_summary.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    SelectedColumns = Table.SelectColumns(
        PromotedHeaders,
        {"city", "grid_latitude", "grid_longitude", "elevation_m"}
    ),
    ChangedTypes = Table.TransformColumnTypes(
        SelectedColumns,
        {
            {"city", type text},
            {"grid_latitude", type number},
            {"grid_longitude", type number},
            {"elevation_m", type number}
        },
        "en-US"
    )
in
    ChangedTypes
