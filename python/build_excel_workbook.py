"""Build the Excel 2021-compatible portfolio workbook for India Urban Weather.

Creates ``excel/urban_weather_analysis.xlsx`` from the verified analytical
CSVs in ``data/processed/analytics/`` without modifying any source CSVs, raw
files, or the SQLite database.

Uses only Excel 2021-compatible formulas (SUMIFS, AVERAGEIFS, COUNTIFS,
IFERROR, INDEX/MATCH, MIN, MAX, SUM, AVERAGE) — never Microsoft 365-only
functions (FILTER, UNIQUE, SORT, XLOOKUP).

Run from the project root:
    C:\\Python314\\python.exe python\\build_excel_workbook.py
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import ColorScaleRule, DataBarRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.table import Table, TableStyleInfo

PROJECT_DIR = Path(__file__).resolve().parents[1]
ANALYTICS_DIR = PROJECT_DIR / "data" / "processed" / "analytics"
EXCEL_DIR = PROJECT_DIR / "excel"
WORKBOOK_PATH = EXCEL_DIR / "urban_weather_analysis.xlsx"

# Palette (clean, executive, understated)
NAVY = "1F4E78"
SLATE = "2F5597"
LIGHT_BLUE = "D9E1F2"
SOFT_GRAY = "F2F4F8"
WHITE = "FFFFFF"
BORDER_COLOR = "BFBFBF"
DARK_TEXT = "1A1A1A"
MUTED_TEXT = "595959"
ACCENT_ORANGE = "ED7D31"
ACCENT_TEAL = "2E75B6"
ACCENT_GREEN = "70AD47"
ACCENT_GRAY = "7F7F7F"

THIN_SIDE = Side(style="thin", color=BORDER_COLOR)
MED_NAVY = Side(style="medium", color=NAVY)
CELL_BORDER = Border(left=THIN_SIDE, right=THIN_SIDE, top=THIN_SIDE, bottom=THIN_SIDE)
HEADER_BORDER = Border(left=THIN_SIDE, right=THIN_SIDE, top=MED_NAVY, bottom=MED_NAVY)

FONT_FAMILY = "Calibri"


def style_title(ws, cell_range: str, text: str, subtitle: str | None = None) -> None:
    """Style a merged banner title block."""
    ws.merge_cells(cell_range)
    top_left = cell_range.split(":")[0]
    cell = ws[top_left]
    cell.value = text
    cell.font = Font(name=FONT_FAMILY, size=15, bold=True, color=WHITE)
    cell.fill = PatternFill("solid", fgColor=NAVY)
    cell.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[cell.row].height = 28

    if subtitle:
        row = cell.row + 1
        start_col = cell_range.split(":")[0]
        end_col = cell_range.split(":")[1]
        col1 = "".join(ch for ch in start_col if ch.isalpha())
        col2 = "".join(ch for ch in end_col if ch.isalpha())
        sub_range = f"{col1}{row}:{col2}{row}"
        ws.merge_cells(sub_range)
        sc = ws[f"{col1}{row}"]
        sc.value = subtitle
        sc.font = Font(name=FONT_FAMILY, size=10, italic=True, color=MUTED_TEXT)
        sc.fill = PatternFill("solid", fgColor=LIGHT_BLUE)
        sc.alignment = Alignment(horizontal="left", vertical="center", indent=1)
        ws.row_dimensions[row].height = 19


def style_section_header(ws, row: int, col_start: int, col_end: int, text: str) -> None:
    """Style a section sub-heading bar."""
    ws.merge_cells(start_row=row, start_column=col_start, end_row=row, end_column=col_end)
    c = ws.cell(row=row, column=col_start, value=text)
    c.font = Font(name=FONT_FAMILY, size=11, bold=True, color=NAVY)
    c.fill = PatternFill("solid", fgColor=LIGHT_BLUE)
    c.alignment = Alignment(horizontal="left", vertical="center", indent=1)
    ws.row_dimensions[row].height = 21


def style_table_header(ws, row: int, col_start: int, col_end: int) -> None:
    """Apply header styling across a row range."""
    ws.row_dimensions[row].height = 26
    for col in range(col_start, col_end + 1):
        c = ws.cell(row=row, column=col)
        c.font = Font(name=FONT_FAMILY, size=10, bold=True, color=WHITE)
        c.fill = PatternFill("solid", fgColor=SLATE)
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = HEADER_BORDER


def write_dataframe_table(
    ws,
    df: pd.DataFrame,
    start_row: int,
    start_col: int,
    table_name: str,
    number_formats: dict[str, str] | None = None,
) -> tuple[int, int]:
    """Write a DataFrame as a formatted Excel Table and return (header_row, last_row)."""
    number_formats = number_formats or {}
    cols = list(df.columns)

    for j, col_name in enumerate(cols):
        c = ws.cell(row=start_row, column=start_col + j, value=col_name)
        c.font = Font(name=FONT_FAMILY, size=10, bold=True, color=WHITE)
        c.fill = PatternFill("solid", fgColor=SLATE)
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = HEADER_BORDER
    ws.row_dimensions[start_row].height = 26

    for i, row_vals in enumerate(df.itertuples(index=False, name=None), start=1):
        r = start_row + i
        for j, val in enumerate(row_vals):
            cell = ws.cell(row=r, column=start_col + j, value=None if pd.isna(val) else val)
            cell.font = Font(name=FONT_FAMILY, size=10, color=DARK_TEXT)
            cell.border = CELL_BORDER
            col_name = cols[j]
            if col_name in number_formats:
                cell.number_format = number_formats[col_name]
            if isinstance(val, (int, float)) and not isinstance(val, bool):
                cell.alignment = Alignment(horizontal="right", vertical="center")
            else:
                cell.alignment = Alignment(horizontal="left", vertical="center")

    last_row = start_row + len(df)
    ref = (
        f"{get_column_letter(start_col)}{start_row}:"
        f"{get_column_letter(start_col + len(cols) - 1)}{last_row}"
    )
    tbl = Table(displayName=table_name, ref=ref)
    tbl.tableStyleInfo = TableStyleInfo(
        name="TableStyleMedium2",
        showFirstColumn=False,
        showLastColumn=False,
        showRowStripes=True,
        showColumnStripes=False,
    )
    ws.add_table(tbl)
    return start_row, last_row


def set_col_widths(ws, widths: dict[str, float]) -> None:
    """Set explicit column widths."""
    for col_letter, width in widths.items():
        ws.column_dimensions[col_letter].width = width


def add_note_box(ws, row: int, col_start: int, col_end: int, text: str, height: int = 34) -> None:
    """Add a compact methodology/assumption callout box."""
    ws.merge_cells(start_row=row, start_column=col_start, end_row=row, end_column=col_end)
    c = ws.cell(row=row, column=col_start, value=text)
    c.font = Font(name=FONT_FAMILY, size=9.5, italic=True, color=DARK_TEXT)
    c.fill = PatternFill("solid", fgColor=SOFT_GRAY)
    c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True, indent=1)
    for col in range(col_start, col_end + 1):
        ws.cell(row=row, column=col).border = CELL_BORDER
    ws.row_dimensions[row].height = height


def build_workbook(output_path: Path = WORKBOOK_PATH) -> dict[str, Any]:
    """Build and save the complete Excel 2021 portfolio workbook."""
    city_df = pd.read_csv(ANALYTICS_DIR / "weather_city_comparison_summary.csv")
    monthly_df = pd.read_csv(ANALYTICS_DIR / "weather_monthly_city_summary.csv")
    seasonal_df = pd.read_csv(ANALYTICS_DIR / "weather_seasonal_city_summary.csv")
    wind_df = pd.read_csv(ANALYTICS_DIR / "wind_direction_distribution.csv")

    wb = Workbook()
    # Rename default sheet
    ws_exec = wb.active
    ws_exec.title = "Executive Summary"

    ws_city = wb.create_sheet("City Comparison")
    ws_month = wb.create_sheet("Monthly Analysis")
    ws_season = wb.create_sheet("Seasonal Analysis")
    ws_year = wb.create_sheet("Yearly Comparison")
    ws_rain = wb.create_sheet("Rainfall Analysis")
    ws_temp = wb.create_sheet("Temperature Analysis")
    ws_dict = wb.create_sheet("Data Dictionary")

    cities = ["Delhi", "Mumbai", "Bengaluru", "Kolkata"]
    seasons = ["Winter", "Pre-monsoon", "Monsoon", "Post-monsoon"]

    # ------------------------------------------------------------------
    # Sheet 2: City Comparison (write early so Executive Summary references it)
    # ------------------------------------------------------------------
    ws_city.views.sheetView[0].showGridLines = False
    style_title(
        ws_city,
        "A1:P1",
        "City Comparison — 2024–2025 Historical Weather Profile",
        "Open-Meteo ERA5 reanalysis | Period: 2024-01-01 to 2025-12-31 (70,176 hourly records; 17,544 per city)",
    )
    city_cols = [
        "city",
        "elevation_m",
        "hours_count",
        "days_count",
        "temp_mean_c",
        "temp_min_c",
        "temp_max_c",
        "temp_range_c",
        "humidity_mean_pct",
        "dew_point_mean_c",
        "total_precipitation_mm",
        "mean_annual_precip_mm",
        "rainy_days",
        "wind_speed_mean_kmh",
        "wind_speed_max_kmh",
        "prevailing_wind_direction",
    ]
    city_view = city_df[city_cols].copy()
    city_fmts = {
        "elevation_m": "0.0",
        "hours_count": "#,##0",
        "days_count": "#,##0",
        "temp_mean_c": "0.00",
        "temp_min_c": "0.0",
        "temp_max_c": "0.0",
        "temp_range_c": "0.0",
        "humidity_mean_pct": "0.00",
        "dew_point_mean_c": "0.00",
        "total_precipitation_mm": "#,##0.0",
        "mean_annual_precip_mm": "#,##0.0",
        "rainy_days": "#,##0",
        "wind_speed_mean_kmh": "0.00",
        "wind_speed_max_kmh": "0.0",
    }
    style_section_header(ws_city, 4, 1, 16, "Table 1: City Profile Summary (Excel Table: tblCityComparison)")
    write_dataframe_table(ws_city, city_view, 5, 1, "tblCityComparison", city_fmts)

    # Conditional formatting on rainfall and mean temperature
    ws_city.conditional_formatting.add(
        "K6:K9",
        DataBarRule(start_type="min", end_type="max", color=ACCENT_TEAL),
    )
    ws_city.conditional_formatting.add(
        "E6:E9",
        ColorScaleRule(
            start_type="min", start_color="DCE6F1",
            mid_type="percentile", mid_value=50, mid_color="FFF2CC",
            end_type="max", end_color="F4B084",
        ),
    )

    # Charts on City Comparison
    ch_hum = BarChart()
    ch_hum.type = "col"
    ch_hum.title = "Mean Relative Humidity (%) by City"
    ch_hum.y_axis.title = "Humidity (%)"
    ch_hum.y_axis.scaling.min = 0
    ch_hum.y_axis.scaling.max = 100
    ch_hum.add_data(Reference(ws_city, min_col=9, min_row=5, max_row=9), titles_from_data=True)
    ch_hum.set_categories(Reference(ws_city, min_col=1, min_row=6, max_row=9))
    ch_hum.legend = None
    ch_hum.width = 16
    ch_hum.height = 9.5
    ws_city.add_chart(ch_hum, "A12")

    ch_wind = BarChart()
    ch_wind.type = "col"
    ch_wind.title = "Wind Speed: Mean vs Maximum (km/h)"
    ch_wind.y_axis.title = "Wind Speed (km/h)"
    ch_wind.add_data(Reference(ws_city, min_col=14, max_col=15, min_row=5, max_row=9), titles_from_data=True)
    ch_wind.set_categories(Reference(ws_city, min_col=1, min_row=6, max_row=9))
    ch_wind.width = 16
    ch_wind.height = 9.5
    ws_city.add_chart(ch_wind, "I12")

    add_note_box(
        ws_city,
        31,
        1,
        16,
        "Note: ERA5 reanalysis data represents ~0.25° grid cells (~25–28 km), not individual street-level weather stations. "
        "Prevailing wind direction excludes calm hours (wind_speed_10m = 0 km/h).",
        height=28,
    )
    set_col_widths(
        ws_city,
        {
            "A": 13, "B": 12, "C": 12, "D": 11, "E": 13, "F": 11, "G": 11, "H": 12,
            "I": 15, "J": 14, "K": 18, "L": 17, "M": 11, "N": 15, "O": 15, "P": 17,
        },
    )
    ws_city.freeze_panes = "A6"

    # ------------------------------------------------------------------
    # Sheet 3: Monthly Analysis
    # ------------------------------------------------------------------
    ws_month.views.sheetView[0].showGridLines = False
    style_title(
        ws_month,
        "A1:N1",
        "Monthly Weather Analysis — Temperature & Rainfall Patterns (2024–2025)",
        "96 city-month records | Precipitation is SUMMED across all hours in each month",
    )
    month_cols = [
        "city",
        "year",
        "year_month",
        "month_number",
        "month_name",
        "season",
        "temp_mean_c",
        "temp_min_c",
        "temp_max_c",
        "humidity_mean_pct",
        "total_precipitation_mm",
        "rainy_days",
        "wind_speed_max_kmh",
        "temp_anomaly_mean_c",
    ]
    month_view = monthly_df[month_cols].copy()
    month_fmts = {
        "temp_mean_c": "0.00",
        "temp_min_c": "0.0",
        "temp_max_c": "0.0",
        "humidity_mean_pct": "0.00",
        "total_precipitation_mm": "#,##0.0",
        "rainy_days": "0",
        "wind_speed_max_kmh": "0.0",
        "temp_anomaly_mean_c": "+0.00;-0.00;0.00",
    }

    # Summary block: Wettest & Hottest month per city (using verified values)
    style_section_header(ws_month, 4, 1, 7, "Table 1: Wettest & Hottest Month per City (2024–2025)")
    headers_m = [
        "City",
        "Wettest Month",
        "Wettest Rain (mm)",
        "Wettest Rainy Days",
        "Hottest Month",
        "Hottest Mean Temp (°C)",
        "Peak Hourly Temp (°C)",
    ]
    for j, h in enumerate(headers_m, start=1):
        ws_month.cell(row=5, column=j, value=h)
    style_table_header(ws_month, 5, 1, 7)

    for i, city in enumerate(cities):
        r = 6 + i
        cdf = monthly_df[monthly_df["city"] == city]
        wet = cdf.loc[cdf["total_precipitation_mm"].idxmax()]
        hot = cdf.loc[cdf["temp_mean_c"].idxmax()]
        vals = [
            city,
            wet["year_month"],
            float(wet["total_precipitation_mm"]),
            int(wet["rainy_days"]),
            hot["year_month"],
            float(hot["temp_mean_c"]),
            float(cdf["temp_max_c"].max()),
        ]
        for j, v in enumerate(vals, start=1):
            cell = ws_month.cell(row=r, column=j, value=v)
            cell.font = Font(name=FONT_FAMILY, size=10, color=DARK_TEXT)
            cell.border = CELL_BORDER
            if j == 3:
                cell.number_format = "#,##0.0"
            elif j in (6, 7):
                cell.number_format = "0.00"
            cell.alignment = Alignment(horizontal="left" if j in (1, 2, 5) else "right", vertical="center")

    # Add a small city-by-month pivot matrix (24 months x 4 cities) for clean line/bar charts
    style_section_header(ws_month, 12, 1, 5, "Monthly Rainfall Matrix (mm, SUMIFS from tblMonthlyWeather)")
    ws_month.cell(row=13, column=1, value="year_month")
    for j, city in enumerate(cities, start=2):
        ws_month.cell(row=13, column=j, value=city)
    style_table_header(ws_month, 13, 1, 5)

    yms = sorted(monthly_df["year_month"].unique().tolist())
    data_start_row = 41
    data_end_row = data_start_row + len(month_view)
    for idx, ym in enumerate(yms):
        r = 14 + idx
        c_ym = ws_month.cell(row=r, column=1, value=ym)
        c_ym.font = Font(name=FONT_FAMILY, size=9.5, color=DARK_TEXT)
        c_ym.border = CELL_BORDER
        for j, city in enumerate(cities, start=2):
            formula = (
                f"=SUMIFS($K${data_start_row + 1}:$K${data_end_row},"
                f"$A${data_start_row + 1}:$A${data_end_row},{get_column_letter(j)}$13,"
                f"$C${data_start_row + 1}:$C${data_end_row},$A{r})"
            )
            cell = ws_month.cell(row=r, column=j, value=formula)
            cell.number_format = "#,##0.0"
            cell.font = Font(name=FONT_FAMILY, size=9.5, color=DARK_TEXT)
            cell.border = CELL_BORDER

    ch_mr = LineChart()
    ch_mr.title = "Monthly Total Rainfall (mm) by City — 2024–2025"
    ch_mr.y_axis.title = "Rainfall (mm)"
    ch_mr.add_data(Reference(ws_month, min_col=2, max_col=5, min_row=13, max_row=37), titles_from_data=True)
    ch_mr.set_categories(Reference(ws_month, min_col=1, min_row=14, max_row=37))
    ch_mr.width = 20
    ch_mr.height = 11.5
    ws_month.add_chart(ch_mr, "G12")

    # Full 96-row Excel Table below
    style_section_header(ws_month, 40, 1, 14, "Table 2: Monthly City Summary Source Table (Excel Table: tblMonthlyWeather)")
    write_dataframe_table(ws_month, month_view, data_start_row, 1, "tblMonthlyWeather", month_fmts)
    ws_month.conditional_formatting.add(
        f"K{data_start_row + 1}:K{data_end_row}",
        DataBarRule(start_type="min", end_type="max", color=ACCENT_TEAL),
    )

    set_col_widths(
        ws_month,
        {
            "A": 13, "B": 11, "C": 13, "D": 13, "E": 13, "F": 14, "G": 13,
            "H": 12, "I": 12, "J": 15, "K": 18, "L": 11, "M": 15, "N": 17,
        },
    )
    ws_month.freeze_panes = "A6"

    # ------------------------------------------------------------------
    # Sheet 4: Seasonal Analysis
    # ------------------------------------------------------------------
    ws_season.views.sheetView[0].showGridLines = False
    style_title(
        ws_season,
        "A1:K1",
        "Seasonal Analysis — Indian Meteorological Seasons (2024–2025)",
        "Winter (Dec–Feb) | Pre-monsoon (Mar–May) | Monsoon (Jun–Sep) | Post-monsoon (Oct–Nov)",
    )

    season_cols = [
        "city",
        "season",
        "days_count",
        "temp_mean_c",
        "temp_min_c",
        "temp_max_c",
        "humidity_mean_pct",
        "total_precipitation_mm",
        "mean_annual_season_precip_mm",
        "rainy_days",
        "prevailing_wind_direction",
    ]
    season_view = seasonal_df[season_cols].copy()
    season_fmts = {
        "days_count": "0",
        "temp_mean_c": "0.00",
        "temp_min_c": "0.0",
        "temp_max_c": "0.0",
        "humidity_mean_pct": "0.00",
        "total_precipitation_mm": "#,##0.0",
        "mean_annual_season_precip_mm": "#,##0.0",
        "rainy_days": "0",
    }

    style_section_header(ws_season, 4, 1, 6, "Table 1: Seasonal Rainfall Share (% of City 2-Year Total)")
    ws_season.cell(row=5, column=1, value="City")
    for j, s_name in enumerate(seasons, start=2):
        ws_season.cell(row=5, column=j, value=s_name)
    ws_season.cell(row=5, column=6, value="Total (%)")
    style_table_header(ws_season, 5, 1, 6)

    for i, city in enumerate(cities):
        r = 6 + i
        c_cell = ws_season.cell(row=r, column=1, value=city)
        c_cell.font = Font(name=FONT_FAMILY, size=10, bold=True, color=DARK_TEXT)
        c_cell.border = CELL_BORDER
        for j, s_name in enumerate(seasons, start=2):
            formula = (
                f"=IFERROR(SUMIFS($H$27:$H$42,$A$27:$A$42,$A{r},$B$27:$B$42,{get_column_letter(j)}$5)"
                f"/SUMIFS($H$27:$H$42,$A$27:$A$42,$A{r}),0)"
            )
            cell = ws_season.cell(row=r, column=j, value=formula)
            cell.number_format = "0.0%"
            cell.font = Font(name=FONT_FAMILY, size=10, color=DARK_TEXT)
            cell.border = CELL_BORDER
        tot_cell = ws_season.cell(row=r, column=6, value=f"=SUM(B{r}:E{r})")
        tot_cell.number_format = "0.0%"
        tot_cell.font = Font(name=FONT_FAMILY, size=10, bold=True, color=DARK_TEXT)
        tot_cell.border = CELL_BORDER

    ws_season.conditional_formatting.add(
        "B6:E9",
        ColorScaleRule(
            start_type="num", start_value=0, start_color="FFFFFF",
            end_type="num", end_value=1, end_color="5B9BD5",
        ),
    )

    ch_seas = BarChart()
    ch_seas.type = "col"
    ch_seas.grouping = "stacked"
    ch_seas.overlap = 100
    ch_seas.title = "Seasonal Rainfall Contribution (% of Total)"
    ch_seas.y_axis.number_format = "0%"
    ch_seas.y_axis.scaling.min = 0
    ch_seas.y_axis.scaling.max = 1
    ch_seas.add_data(Reference(ws_season, min_col=2, max_col=5, min_row=5, max_row=9), titles_from_data=True)
    ch_seas.set_categories(Reference(ws_season, min_col=1, min_row=6, max_row=9))
    ch_seas.width = 17
    ch_seas.height = 9.5
    ws_season.add_chart(ch_seas, "A11")

    style_section_header(ws_season, 25, 1, 11, "Table 2: Seasonal City Summary (Excel Table: tblSeasonalWeather)")
    write_dataframe_table(ws_season, season_view, 26, 1, "tblSeasonalWeather", season_fmts)

    set_col_widths(
        ws_season,
        {
            "A": 14, "B": 14, "C": 14, "D": 14, "E": 14, "F": 12,
            "G": 15, "H": 18, "I": 20, "J": 12, "K": 18,
        },
    )
    ws_season.freeze_panes = "A6"

    # ------------------------------------------------------------------
    # Sheet 5: Yearly Comparison (2024 vs 2025)
    # ------------------------------------------------------------------
    ws_year.views.sheetView[0].showGridLines = False
    style_title(
        ws_year,
        "A1:K1",
        "Yearly Comparison — 2024 vs 2025",
        "Two-year comparison only — NOT a long-term climate warming or cooling trend",
    )
    style_section_header(ws_year, 4, 1, 11, "Table 1: 2024 vs 2025 Temperature & Rainfall Comparison (Formula-Driven from tblMonthlyWeather)")
    y_headers = [
        "City",
        "2024 Avg Temp (°C)",
        "2025 Avg Temp (°C)",
        "Temp Change (°C)",
        "Temp Change (%)",
        "2024 Total Rain (mm)",
        "2025 Total Rain (mm)",
        "Rain Change (mm)",
        "Rain Change (%)",
        "2024 Avg RH (%)",
        "2025 Avg RH (%)",
    ]
    for j, h in enumerate(y_headers, start=1):
        ws_year.cell(row=5, column=j, value=h)
    style_table_header(ws_year, 5, 1, 11)

    m_start, m_end = 42, 137  # rows in tblMonthlyWeather
    for i, city in enumerate(cities):
        r = 6 + i
        ws_year.cell(row=r, column=1, value=city).font = Font(name=FONT_FAMILY, size=10, bold=True, color=DARK_TEXT)
        formulas = [
            f"=AVERAGEIFS('Monthly Analysis'!$G${m_start}:$G${m_end},'Monthly Analysis'!$A${m_start}:$A${m_end},$A{r},'Monthly Analysis'!$B${m_start}:$B${m_end},2024)",
            f"=AVERAGEIFS('Monthly Analysis'!$G${m_start}:$G${m_end},'Monthly Analysis'!$A${m_start}:$A${m_end},$A{r},'Monthly Analysis'!$B${m_start}:$B${m_end},2025)",
            f"=C{r}-B{r}",
            f"=IFERROR((C{r}-B{r})/B{r},0)",
            f"=SUMIFS('Monthly Analysis'!$K${m_start}:$K${m_end},'Monthly Analysis'!$A${m_start}:$A${m_end},$A{r},'Monthly Analysis'!$B${m_start}:$B${m_end},2024)",
            f"=SUMIFS('Monthly Analysis'!$K${m_start}:$K${m_end},'Monthly Analysis'!$A${m_start}:$A${m_end},$A{r},'Monthly Analysis'!$B${m_start}:$B${m_end},2025)",
            f"=G{r}-F{r}",
            f"=IFERROR((G{r}-F{r})/F{r},0)",
            f"=AVERAGEIFS('Monthly Analysis'!$J${m_start}:$J${m_end},'Monthly Analysis'!$A${m_start}:$A${m_end},$A{r},'Monthly Analysis'!$B${m_start}:$B${m_end},2024)",
            f"=AVERAGEIFS('Monthly Analysis'!$J${m_start}:$J${m_end},'Monthly Analysis'!$A${m_start}:$A${m_end},$A{r},'Monthly Analysis'!$B${m_start}:$B${m_end},2025)",
        ]
        fmts = ["0.00", "0.00", "+0.00;-0.00;0.00", "+0.0%;-0.0%;0.0%", "#,##0.0", "#,##0.0", "+#,##0.0;-#,##0.0;0.0", "+0.0%;-0.0%;0.0%", "0.00", "0.00"]
        ws_year.cell(row=r, column=1).border = CELL_BORDER
        for j, (f_str, fmt) in enumerate(zip(formulas, fmts), start=2):
            c = ws_year.cell(row=r, column=j, value=f_str)
            c.number_format = fmt
            c.font = Font(name=FONT_FAMILY, size=10, color=DARK_TEXT)
            c.border = CELL_BORDER
            c.alignment = Alignment(horizontal="right", vertical="center")

    ch_yr = BarChart()
    ch_yr.type = "col"
    ch_yr.title = "Total Annual Rainfall (mm): 2024 vs 2025"
    ch_yr.y_axis.title = "Rainfall (mm)"
    ch_yr.add_data(Reference(ws_year, min_col=6, max_col=7, min_row=5, max_row=9), titles_from_data=True)
    ch_yr.set_categories(Reference(ws_year, min_col=1, min_row=6, max_row=9))
    ch_yr.width = 16
    ch_yr.height = 9.5
    ws_year.add_chart(ch_yr, "A12")

    ch_yt = BarChart()
    ch_yt.type = "col"
    ch_yt.title = "Mean Temperature (°C): 2024 vs 2025"
    ch_yt.y_axis.title = "Temperature (°C)"
    ch_yt.add_data(Reference(ws_year, min_col=2, max_col=3, min_row=5, max_row=9), titles_from_data=True)
    ch_yt.set_categories(Reference(ws_year, min_col=1, min_row=6, max_row=9))
    ch_yt.width = 16
    ch_yt.height = 9.5
    ws_year.add_chart(ch_yt, "G12")

    add_note_box(
        ws_year,
        30,
        1,
        11,
        "Methodological Note: 2024 was a leap year (366 days) and 2025 had 365 days. Because this table compares only two years "
        "(2024 vs 2025), observed differences represent short-term interannual variability — NOT long-term climate change. "
        "Note also that unweighted monthly means match hourly means within ~0.01°C.",
        height=34,
    )
    set_col_widths(
        ws_year,
        {
            "A": 13, "B": 15, "C": 15, "D": 15, "E": 13, "F": 16,
            "G": 16, "H": 15, "I": 13, "J": 14, "K": 14,
        },
    )
    ws_year.freeze_panes = "A6"

    # ------------------------------------------------------------------
    # Sheet 6: Rainfall Analysis
    # ------------------------------------------------------------------
    ws_rain.views.sheetView[0].showGridLines = False
    style_title(
        ws_rain,
        "A1:H1",
        "Rainfall Analysis — Totals, Rainy Days & Seasonal Distribution",
        "All rainfall totals use SUM (never AVERAGE) | Source: weather_seasonal_city_summary & weather_city_comparison_summary",
    )

    style_section_header(ws_rain, 4, 1, 6, "Table 1: Total Rainfall (mm) Matrix by City & Season")
    ws_rain.cell(row=5, column=1, value="City")
    for j, s_name in enumerate(seasons, start=2):
        ws_rain.cell(row=5, column=j, value=s_name)
    ws_rain.cell(row=5, column=6, value="2-Year Total (mm)")
    style_table_header(ws_rain, 5, 1, 6)

    for i, city in enumerate(cities):
        r = 6 + i
        c_cell = ws_rain.cell(row=r, column=1, value=city)
        c_cell.font = Font(name=FONT_FAMILY, size=10, bold=True, color=DARK_TEXT)
        c_cell.border = CELL_BORDER
        for j, s_name in enumerate(seasons, start=2):
            formula = (
                f"=SUMIFS('Seasonal Analysis'!$H$27:$H$42,"
                f"'Seasonal Analysis'!$A$27:$A$42,$A{r},"
                f"'Seasonal Analysis'!$B$27:$B$42,{get_column_letter(j)}$5)"
            )
            c = ws_rain.cell(row=r, column=j, value=formula)
            c.number_format = "#,##0.0"
            c.font = Font(name=FONT_FAMILY, size=10, color=DARK_TEXT)
            c.border = CELL_BORDER
        tot = ws_rain.cell(row=r, column=6, value=f"=SUM(B{r}:E{r})")
        tot.number_format = "#,##0.0"
        tot.font = Font(name=FONT_FAMILY, size=10, bold=True, color=DARK_TEXT)
        tot.border = CELL_BORDER

    ch_rain = BarChart()
    ch_rain.type = "col"
    ch_rain.title = "Seasonal Total Rainfall (mm) by City — 2024–2025"
    ch_rain.y_axis.title = "Rainfall (mm)"
    ch_rain.add_data(Reference(ws_rain, min_col=2, max_col=5, min_row=5, max_row=9), titles_from_data=True)
    ch_rain.set_categories(Reference(ws_rain, min_col=1, min_row=6, max_row=9))
    ch_rain.width = 18
    ch_rain.height = 10
    ws_rain.add_chart(ch_rain, "A11")

    # Add wind direction distribution table here? Better keep clean on Rainfall Analysis:
    # Include PivotTable creation instructions for Excel 2021 right below the chart.
    add_note_box(
        ws_rain,
        30,
        1,
        6,
        "How to add an interactive PivotTable in Excel 2021: Click inside tblMonthlyWeather on the 'Monthly Analysis' tab -> "
        "Insert -> PivotTable -> New Worksheet. Drag 'city' to Rows, 'season' to Columns, and 'total_precipitation_mm' (SUM) to Values. "
        "Then click PivotChart to create an interactive chart with slicers.",
        height=40,
    )

    set_col_widths(ws_rain, {"A": 14, "B": 15, "C": 15, "D": 15, "E": 15, "F": 18, "G": 14, "H": 14})
    ws_rain.freeze_panes = "A6"

    # ------------------------------------------------------------------
    # Sheet 7: Temperature Analysis
    # ------------------------------------------------------------------
    ws_temp.views.sheetView[0].showGridLines = False
    style_title(
        ws_temp,
        "A1:H1",
        "Temperature Analysis — Ranges, Extremes & Monthly Anomalies",
        "Anomaly baseline = 2-year intra-dataset monthly mean per city (2024–2025 only; NOT a WMO 30-year normal)",
    )

    style_section_header(ws_temp, 4, 1, 6, "Table 1: City Temperature Extremes (Linked to tblCityComparison)")
    t_headers = ["City", "Mean (°C)", "Min (°C)", "Max (°C)", "Range (°C)", "Hot Hours (>=40°C)"]
    for j, h in enumerate(t_headers, start=1):
        ws_temp.cell(row=5, column=j, value=h)
    style_table_header(ws_temp, 5, 1, 6)

    for i, city in enumerate(cities):
        r = 6 + i
        hot_hrs = int(city_df.loc[city_df["city"] == city, "hot_hours_ge_40c"].iloc[0])
        ws_temp.cell(row=r, column=1, value=city).font = Font(name=FONT_FAMILY, size=10, bold=True, color=DARK_TEXT)
        ws_temp.cell(row=r, column=1).border = CELL_BORDER
        refs = [
            f"=SUMIFS('City Comparison'!$E$6:$E$9,'City Comparison'!$A$6:$A$9,$A{r})",
            f"=SUMIFS('City Comparison'!$F$6:$F$9,'City Comparison'!$A$6:$A$9,$A{r})",
            f"=SUMIFS('City Comparison'!$G$6:$G$9,'City Comparison'!$A$6:$A$9,$A{r})",
            f"=D{r}-C{r}",
            hot_hrs,
        ]
        fmts = ["0.00", "0.0", "0.0", "0.0", "#,##0"]
        for j, (val, fmt) in enumerate(zip(refs, fmts), start=2):
            c = ws_temp.cell(row=r, column=j, value=val)
            c.number_format = fmt
            c.font = Font(name=FONT_FAMILY, size=10, color=DARK_TEXT)
            c.border = CELL_BORDER
            c.alignment = Alignment(horizontal="right", vertical="center")

    ch_temp = BarChart()
    ch_temp.type = "col"
    ch_temp.title = "Temperature Summary (°C): Mean, Min & Max"
    ch_temp.y_axis.title = "Temperature (°C)"
    ch_temp.add_data(Reference(ws_temp, min_col=2, max_col=4, min_row=5, max_row=9), titles_from_data=True)
    ch_temp.set_categories(Reference(ws_temp, min_col=1, min_row=6, max_row=9))
    ch_temp.width = 17
    ch_temp.height = 9.5
    ws_temp.add_chart(ch_temp, "A11")

    # Small monthly anomaly selector note + anomaly table from tblMonthlyWeather
    add_note_box(
        ws_temp,
        30,
        1,
        6,
        "Baseline Caveat: A formal climatological temperature anomaly requires a 30-year baseline (e.g., 1991–2020). "
        "In this project, temp_anomaly_mean_c compares each month against that city's 2024–2025 average for the same calendar month.",
        height=34,
    )
    set_col_widths(ws_temp, {"A": 14, "B": 13, "C": 12, "D": 12, "E": 12, "F": 18, "G": 14, "H": 14})
    ws_temp.freeze_panes = "A6"

    # ------------------------------------------------------------------
    # Sheet 1: Executive Summary
    # ------------------------------------------------------------------
    ws_exec.views.sheetView[0].showGridLines = False
    style_title(
        ws_exec,
        "A1:H1",
        "India Urban Climate & Air Quality Intelligence — Executive Summary",
        "Historical Weather Analysis (2024-01-01 to 2025-12-31) | Delhi, Mumbai, Bengaluru & Kolkata | ERA5 Reanalysis",
    )

    # KPI Cards (Row 4-5)
    kpis = [
        ("A", "B", "TOTAL RAINFALL (4 CITIES)", "=SUM('City Comparison'!K6:K9)", '#,##0.0" mm"'),
        ("C", "D", "MEAN TEMPERATURE", "=AVERAGE('City Comparison'!E6:E9)", '0.00" °C"'),
        ("E", "F", "PEAK TEMPERATURE RECORDED", "=MAX('City Comparison'!G6:G9)", '0.0" °C"'),
        ("G", "H", "MAX WIND SPEED RECORDED", "=MAX('City Comparison'!O6:O9)", '0.0" km/h"'),
    ]
    for c1, c2, label, formula, num_fmt in kpis:
        ws_exec.merge_cells(f"{c1}4:{c2}4")
        ws_exec.merge_cells(f"{c1}5:{c2}5")
        lbl = ws_exec[f"{c1}4"]
        lbl.value = label
        lbl.font = Font(name=FONT_FAMILY, size=8.5, bold=True, color=SLATE)
        lbl.fill = PatternFill("solid", fgColor=LIGHT_BLUE)
        lbl.alignment = Alignment(horizontal="center", vertical="center")
        lbl.border = CELL_BORDER
        val = ws_exec[f"{c1}5"]
        val.value = formula
        val.number_format = num_fmt
        val.font = Font(name=FONT_FAMILY, size=16, bold=True, color=NAVY)
        val.fill = PatternFill("solid", fgColor=SOFT_GRAY)
        val.alignment = Alignment(horizontal="center", vertical="center")
        val.border = CELL_BORDER
        ws_exec[f"{c2}4"].border = CELL_BORDER
        ws_exec[f"{c2}5"].border = CELL_BORDER
    ws_exec.row_dimensions[4].height = 18
    ws_exec.row_dimensions[5].height = 30

    # Summary Table (linked to City Comparison via formulas)
    style_section_header(ws_exec, 7, 1, 8, "City KPI Summary (2024–2025, Linked Dynamically)")
    exec_headers = [
        "City",
        "Total Rain (mm)",
        "Avg Temp (°C)",
        "Avg Humidity (%)",
        "Min Temp (°C)",
        "Max Temp (°C)",
        "Max Wind (km/h)",
        "Prevailing Wind",
    ]
    for j, h in enumerate(exec_headers, start=1):
        ws_exec.cell(row=8, column=j, value=h)
    style_table_header(ws_exec, 8, 1, 8)

    for i, city in enumerate(cities):
        r = 9 + i
        c_name = ws_exec.cell(row=r, column=1, value=city)
        c_name.font = Font(name=FONT_FAMILY, size=10, bold=True, color=DARK_TEXT)
        c_name.border = CELL_BORDER
        formulas = [
            (f"=SUMIFS('City Comparison'!$K$6:$K$9,'City Comparison'!$A$6:$A$9,$A{r})", "#,##0.0"),
            (f"=AVERAGEIFS('City Comparison'!$E$6:$E$9,'City Comparison'!$A$6:$A$9,$A{r})", "0.00"),
            (f"=AVERAGEIFS('City Comparison'!$I$6:$I$9,'City Comparison'!$A$6:$A$9,$A{r})", "0.00"),
            (f"=SUMIFS('City Comparison'!$F$6:$F$9,'City Comparison'!$A$6:$A$9,$A{r})", "0.0"),
            (f"=SUMIFS('City Comparison'!$G$6:$G$9,'City Comparison'!$A$6:$A$9,$A{r})", "0.0"),
            (f"=SUMIFS('City Comparison'!$O$6:$O$9,'City Comparison'!$A$6:$A$9,$A{r})", "0.0"),
            (f"=INDEX('City Comparison'!$P$6:$P$9,MATCH($A{r},'City Comparison'!$A$6:$A$9,0))", "@"),
        ]
        for j, (f_str, fmt) in enumerate(formulas, start=2):
            c = ws_exec.cell(row=r, column=j, value=f_str)
            c.number_format = fmt
            c.font = Font(name=FONT_FAMILY, size=10, color=DARK_TEXT)
            c.border = CELL_BORDER
            c.alignment = Alignment(horizontal="center" if j == 8 else "right", vertical="center")

    # Data Validation dropdown on a quick lookup helper (Excel 2021 compatible)
    dv = DataValidation(type="list", formula1='"Delhi,Mumbai,Bengaluru,Kolkata"', allow_blank=False)
    ws_exec.add_data_validation(dv)
    dv.add(ws_exec["A9"])

    # Charts on Executive Summary
    ch_ex_rain = BarChart()
    ch_ex_rain.type = "col"
    ch_ex_rain.title = "Total Rainfall (mm) by City — 2024–2025"
    ch_ex_rain.y_axis.title = "Rainfall (mm)"
    ch_ex_rain.add_data(Reference(ws_exec, min_col=2, min_row=8, max_row=12), titles_from_data=True)
    ch_ex_rain.set_categories(Reference(ws_exec, min_col=1, min_row=9, max_row=12))
    ch_ex_rain.legend = None
    ch_ex_rain.width = 14
    ch_ex_rain.height = 9
    ws_exec.add_chart(ch_ex_rain, "A15")

    ch_ex_temp = BarChart()
    ch_ex_temp.type = "col"
    ch_ex_temp.title = "Mean Temperature (°C) by City — 2024–2025"
    ch_ex_temp.y_axis.title = "Temperature (°C)"
    ch_ex_temp.add_data(Reference(ws_exec, min_col=3, min_row=8, max_row=12), titles_from_data=True)
    ch_ex_temp.set_categories(Reference(ws_exec, min_col=1, min_row=9, max_row=12))
    ch_ex_temp.legend = None
    ch_ex_temp.width = 14
    ch_ex_temp.height = 9
    ws_exec.add_chart(ch_ex_temp, "E15")

    style_section_header(ws_exec, 33, 1, 8, "Key Analytical Findings (Verified Against Python & SQLite)")
    findings = [
        "• Warmest & wettest city: Mumbai recorded the highest mean temperature (27.32°C) and total rainfall (4,333.8 mm; 3,887.0 mm in Monsoon).",
        "• Extreme temperature swing: Delhi ranged from 4.7°C to 46.5°C and experienced 428 hours at or above 40°C (Kolkata: 16; Mumbai & Bengaluru: 0).",
        "• Most humid & gusty: Kolkata had the highest mean humidity (80.12%), most rainy days (430), and highest wind speed (44.5 km/h).",
        "• Coolest climate: Bengaluru averaged 23.97°C (910 m elevation) with dominant westerly winds (W, 32.6% of non-calm hours).",
        "• 2024 vs 2025 snapshot: All 4 cities averaged slightly cooler in 2025 (Bengaluru -1.23°C, Kolkata -0.43°C, Delhi -0.39°C, Mumbai -0.30°C) — short-term variability, not a long-term trend.",
    ]
    for idx, text in enumerate(findings):
        r = 34 + idx
        ws_exec.merge_cells(f"A{r}:H{r}")
        cell = ws_exec[f"A{r}"]
        cell.value = text
        cell.font = Font(name=FONT_FAMILY, size=10, color=DARK_TEXT)
        cell.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True, indent=1)
        ws_exec.row_dimensions[r].height = 20

    set_col_widths(
        ws_exec,
        {"A": 14, "B": 16, "C": 14, "D": 16, "E": 14, "F": 14, "G": 15, "H": 16},
    )
    ws_exec.freeze_panes = "A9"

    # ------------------------------------------------------------------
    # Sheet 8: Data Dictionary
    # ------------------------------------------------------------------
    ws_dict.views.sheetView[0].showGridLines = False
    style_title(
        ws_dict,
        "A1:E1",
        "Data Dictionary, Excel Compatibility & PivotTable Guide",
        "Workbook: excel/urban_weather_analysis.xlsx | Compatible with Excel 2021 (no Microsoft 365-only functions)",
    )
    dict_rows = [
        ("Executive Summary", "Dashboard", "KPI cards, dynamic SUMIFS/AVERAGEIFS/INDEX-MATCH city table, charts & findings", "Linked to City Comparison", "All Excel 2021"),
        ("City Comparison", "tblCityComparison", "4-row profile comparing temperature, humidity, rainfall (SUM), wind & elevation", "weather_city_comparison_summary.csv", "4 rows x 16 cols"),
        ("Monthly Analysis", "tblMonthlyWeather", "96 city-month rows, wettest/hottest summary & 24-month rainfall matrix", "weather_monthly_city_summary.csv", "96 rows x 14 cols"),
        ("Seasonal Analysis", "tblSeasonalWeather", "16 city-season rows & seasonal rainfall contribution % stacked chart", "weather_seasonal_city_summary.csv", "16 rows x 11 cols"),
        ("Yearly Comparison", "Formula summary", "2024 vs 2025 comparison using SUMIFS/AVERAGEIFS/IFERROR (two-year snapshot)", "Linked to tblMonthlyWeather", "4 cities"),
        ("Rainfall Analysis", "Formula matrix", "Seasonal rainfall totals (SUM) and Excel 2021 PivotTable setup guide", "Linked to tblSeasonalWeather", "4 cities x 4 seasons"),
        ("Temperature Analysis", "Formula summary", "Mean/min/max/range, hot hours (>=40°C) & anomaly baseline caveat", "Linked to City Comparison", "4 cities"),
        ("Data Dictionary", "Reference", "Sheet guide, formulas, thresholds & assumptions", "docs/DATA_DICTIONARY.md", "Documentation"),
    ]
    style_section_header(ws_dict, 4, 1, 5, "Workbook Sheets & Source Lineage")
    for j, h in enumerate(["Worksheet", "Table / Type", "Purpose", "Source", "Notes"], start=1):
        ws_dict.cell(row=5, column=j, value=h)
    style_table_header(ws_dict, 5, 1, 5)
    for i, row_vals in enumerate(dict_rows, start=6):
        for j, v in enumerate(row_vals, start=1):
            c = ws_dict.cell(row=i, column=j, value=v)
            c.font = Font(name=FONT_FAMILY, size=9.5, color=DARK_TEXT)
            c.border = CELL_BORDER
            c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
        ws_dict.row_dimensions[i].height = 22

    # Wind distribution reference count note
    add_note_box(
        ws_dict,
        15,
        1,
        5,
        "Wind Direction & Hourly Note: To keep this workbook lightweight and responsive on 8 GB RAM, the 70,176-row hourly file "
        "is NOT duplicated inside Excel. Use data/processed/analytics/weather_hourly_enriched.csv or data/india_urban_intelligence.db "
        f"when hourly drill-downs are needed. Wind distribution summary ({len(wind_df)} rows) is documented in docs/DATA_DICTIONARY.md.",
        height=38,
    )
    add_note_box(
        ws_dict,
        17,
        1,
        5,
        "Excel 2021 PivotTable Note: Because automated COM PivotTable creation requires an interactive desktop Excel session, "
        "this workbook uses genuine Excel Tables (tblCityComparison, tblMonthlyWeather, tblSeasonalWeather) and Excel 2021 formulas "
        "rather than fake PivotTables. To add a PivotTable: select any cell inside a Table -> Insert -> PivotTable -> New Worksheet.",
        height=40,
    )
    set_col_widths(ws_dict, {"A": 22, "B": 20, "C": 44, "D": 30, "E": 20})

    EXCEL_DIR.mkdir(parents=True, exist_ok=True)
    wb.save(output_path)
    return {
        "workbook_path": output_path,
        "sheet_names": wb.sheetnames,
        "size_bytes": output_path.stat().st_size,
    }


def main() -> int:
    result = build_workbook(WORKBOOK_PATH)
    print("\n========== EXCEL WORKBOOK BUILD REPORT ==========")
    print(f"Workbook: {result['workbook_path']}")
    print(f"Size:     {result['size_bytes'] / 1024:.1f} KB")
    print(f"Sheets ({len(result['sheet_names'])}): {', '.join(result['sheet_names'])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
