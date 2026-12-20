// ============================================================================
// Query: Dim_Date
// Source: Generated in Power Query (2024-01-01 through 2025-12-31, 731 days)
// Purpose: Official Date dimension marked as Date Table in Power BI Desktop
// Primary Key: Date
// ============================================================================
let
    StartDate = #date(2024, 1, 1),
    EndDate = #date(2025, 12, 31),
    DayCount = Duration.Days(EndDate - StartDate) + 1,
    DateList = List.Dates(StartDate, DayCount, #duration(1, 0, 0, 0)),
    BaseTable = Table.FromList(DateList, Splitter.SplitByNothing(), {"Date"}, null, ExtraValues.Error),
    TypedDate = Table.TransformColumnTypes(BaseTable, {{"Date", type date}}),
    AddYear = Table.AddColumn(TypedDate, "Year", each Date.Year([Date]), Int64.Type),
    AddMonthNumber = Table.AddColumn(AddYear, "Month Number", each Date.Month([Date]), Int64.Type),
    AddMonthName = Table.AddColumn(AddMonthNumber, "Month Name", each Date.MonthName([Date], "en-US"), type text),
    AddQuarter = Table.AddColumn(AddMonthName, "Quarter", each Date.QuarterOfYear([Date]), Int64.Type),
    AddDay = Table.AddColumn(AddQuarter, "Day", each Date.Day([Date]), Int64.Type),
    AddDayName = Table.AddColumn(AddDay, "Day Name", each Date.DayOfWeekName([Date], "en-US"), type text),
    AddWeekendFlag = Table.AddColumn(
        AddDayName,
        "Weekend Flag",
        each Date.DayOfWeek([Date], Day.Monday) >= 5,
        type logical
    ),
    AddSeason = Table.AddColumn(
        AddWeekendFlag,
        "Season",
        each
            let m = [Month Number]
            in
                if List.Contains({12, 1, 2}, m) then "Winter"
                else if List.Contains({3, 4, 5}, m) then "Pre-monsoon"
                else if List.Contains({6, 7, 8, 9}, m) then "Monsoon"
                else "Post-monsoon",
        type text
    ),
    AddSeasonOrder = Table.AddColumn(
        AddSeason,
        "Season Order",
        each
            let s = [Season]
            in
                if s = "Winter" then 1
                else if s = "Pre-monsoon" then 2
                else if s = "Monsoon" then 3
                else 4,
        Int64.Type
    )
in
    AddSeasonOrder
