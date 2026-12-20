"""Build all visuals on PBIR Page 2 (Climate & Seasonal Analysis).

Follows the exact Power BI Desktop-generated visualContainer/2.15.0 structures
and the Premium Editorial Climate Atlas design system.

Leaves Page 1 and Page 3 untouched, and never modifies the semantic model,
original PBIX, or backups.

Run from project root:
    python powerbi/build_page2_climate_seasonal.py
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

PROJECT_DIR = Path(__file__).resolve().parents[1]
PAGE_DIR = (
    PROJECT_DIR
    / "powerbi"
    / "india_urban_weather.Report"
    / "definition"
    / "pages"
    / "a1b2c3d4e5f607182930"
)
VISUALS_DIR = PAGE_DIR / "visuals"
SCHEMA_URL = (
    "https://developer.microsoft.com/json-schemas/fabric/item/report/"
    "definition/visualContainer/2.15.0/schema.json"
)

# Editorial Climate Atlas colour palette
WARM_IVORY = "#F1EDE3"
SOFT_PAPER = "#F8F5EE"
HAIRLINE_RULE = "#D8D1C2"
SOFT_CHARCOAL = "#292923"
MUTED_SLATE = "#5D5A50"

CITY_COLORS = {
    "Delhi": "#A64B2A",
    "Mumbai": "#2C5F6E",
    "Kolkata": "#5E7A61",
    "Bengaluru": "#8C723C",
}


def make_filter_id(seed: str) -> str:
    return hashlib.sha1(seed.encode("utf-8")).hexdigest()[:20]


def make_measure_field(property_name: str, entity: str = "_Measures") -> dict[str, Any]:
    return {
        "Measure": {
            "Expression": {"SourceRef": {"Entity": entity}},
            "Property": property_name,
        }
    }


def make_column_field(entity: str, property_name: str) -> dict[str, Any]:
    return {
        "Column": {
            "Expression": {"SourceRef": {"Entity": entity}},
            "Property": property_name,
        }
    }


def make_literal_color(hex_color: str) -> dict[str, Any]:
    return {"solid": {"color": {"expr": {"Literal": {"Value": f"'{hex_color}'"}}}}}


def make_literal_str(value: str) -> dict[str, Any]:
    return {"expr": {"Literal": {"Value": f"'{value}'"}}}


def make_literal_bool(value: bool) -> dict[str, Any]:
    return {"expr": {"Literal": {"Value": "true" if value else "false"}}}


def make_literal_num(value: str) -> dict[str, Any]:
    return {"expr": {"Literal": {"Value": value}}}


def make_city_data_points() -> list[dict[str, Any]]:
    points = []
    for city, hex_color in CITY_COLORS.items():
        points.append(
            {
                "properties": {"fill": make_literal_color(hex_color)},
                "selector": {
                    "data": [
                        {
                            "scopeId": {
                                "Comparison": {
                                    "ComparisonKind": 0,
                                    "Left": make_column_field("Dim_City", "city"),
                                    "Right": {"Literal": {"Value": f"'{city}'"}},
                                }
                            }
                        }
                    ]
                },
            }
        )
    return points


def make_title_objects(title_text: str, subtitle_text: str) -> dict[str, Any]:
    return {
        "title": [
            {
                "properties": {
                    "show": make_literal_bool(True),
                    "text": make_literal_str(title_text),
                    "fontFamily": make_literal_str("Georgia"),
                    "fontSize": make_literal_num("13D"),
                    "bold": make_literal_bool(True),
                    "fontColor": make_literal_color(SOFT_CHARCOAL),
                }
            }
        ],
        "subTitle": [
            {
                "properties": {
                    "show": make_literal_bool(True),
                    "text": make_literal_str(subtitle_text),
                    "fontFamily": make_literal_str("Segoe UI"),
                    "fontSize": make_literal_num("9.5D"),
                    "italic": make_literal_bool(True),
                    "fontColor": make_literal_color(MUTED_SLATE),
                }
            }
        ],
        "background": [
            {
                "properties": {
                    "show": make_literal_bool(True),
                    "color": make_literal_color(SOFT_PAPER),
                    "transparency": make_literal_num("0D"),
                }
            }
        ],
        "border": [
            {
                "properties": {
                    "show": make_literal_bool(True),
                    "color": make_literal_color(HAIRLINE_RULE),
                    "radius": make_literal_num("0D"),
                }
            }
        ],
    }


def make_textbox(
    visual_id: str,
    paragraphs: list[list[dict[str, Any]]],
    x: int,
    y: int,
    w: int,
    h: int,
    z: int,
) -> dict[str, Any]:
    return {
        "$schema": SCHEMA_URL,
        "name": visual_id,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "textbox",
            "objects": {
                "general": [
                    {
                        "properties": {
                            "paragraphs": [{"textRuns": runs} for runs in paragraphs]
                        }
                    }
                ]
            },
            "drillFilterOtherVisuals": True,
        },
    }


def make_slicer(
    visual_id: str,
    entity: str,
    column: str,
    x: int,
    y: int,
    w: int,
    h: int,
    z: int,
) -> dict[str, Any]:
    return {
        "$schema": SCHEMA_URL,
        "name": visual_id,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "slicer",
            "query": {
                "queryState": {
                    "Values": {
                        "projections": [
                            {
                                "field": make_column_field(entity, column),
                                "queryRef": f"{entity}.{column}",
                                "nativeQueryRef": column,
                                "active": True,
                            }
                        ]
                    }
                }
            },
            "objects": {
                "data": [{"properties": {"mode": make_literal_str("Dropdown")}}],
                "header": [
                    {
                        "properties": {
                            "show": make_literal_bool(True),
                            "fontColor": make_literal_color(MUTED_SLATE),
                            "fontFamily": make_literal_str("Segoe UI"),
                            "textSize": make_literal_num("9D"),
                        }
                    }
                ],
                "items": [
                    {
                        "properties": {
                            "fontColor": make_literal_color(SOFT_CHARCOAL),
                            "background": make_literal_color(SOFT_PAPER),
                        }
                    }
                ],
            },
            "drillFilterOtherVisuals": True,
        },
    }


def make_multi_city_chart(
    visual_id: str,
    visual_type: str,
    category_entity: str,
    category_col: str,
    measure_name: str,
    title: str,
    subtitle: str,
    x: int,
    y: int,
    w: int,
    h: int,
    z: int,
    show_data_labels: bool = False,
) -> dict[str, Any]:
    objects: dict[str, Any] = {
        "dataPoint": make_city_data_points(),
        "legend": [
            {
                "properties": {
                    "show": make_literal_bool(True),
                    "position": make_literal_str("Top"),
                    "fontFamily": make_literal_str("Segoe UI"),
                    "fontSize": make_literal_num("9D"),
                    "labelColor": make_literal_color(SOFT_CHARCOAL),
                }
            }
        ],
        "categoryAxis": [
            {
                "properties": {
                    "labelColor": make_literal_color(MUTED_SLATE),
                    "fontFamily": make_literal_str("Segoe UI"),
                    "fontSize": make_literal_num("9D"),
                    "showAxisTitle": make_literal_bool(False),
                }
            }
        ],
        "valueAxis": [
            {
                "properties": {
                    "labelColor": make_literal_color(MUTED_SLATE),
                    "fontFamily": make_literal_str("Segoe UI"),
                    "fontSize": make_literal_num("9D"),
                    "gridlineColor": make_literal_color(HAIRLINE_RULE),
                    "showAxisTitle": make_literal_bool(False),
                }
            }
        ],
    }
    if show_data_labels:
        objects["labels"] = [
            {
                "properties": {
                    "show": make_literal_bool(True),
                    "fontFamily": make_literal_str("Segoe UI"),
                    "fontSize": make_literal_num("8.5D"),
                    "color": make_literal_color(SOFT_CHARCOAL),
                }
            }
        ]

    return {
        "$schema": SCHEMA_URL,
        "name": visual_id,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": visual_type,
            "query": {
                "queryState": {
                    "Category": {
                        "projections": [
                            {
                                "field": make_column_field(category_entity, category_col),
                                "queryRef": f"{category_entity}.{category_col}",
                                "nativeQueryRef": category_col,
                                "active": True,
                            }
                        ]
                    },
                    "Series": {
                        "projections": [
                            {
                                "field": make_column_field("Dim_City", "city"),
                                "queryRef": "Dim_City.city",
                                "nativeQueryRef": "city",
                                "active": True,
                            }
                        ]
                    },
                    "Y": {
                        "projections": [
                            {
                                "field": make_measure_field(measure_name),
                                "queryRef": f"_Measures.{measure_name}",
                                "nativeQueryRef": measure_name,
                            }
                        ]
                    },
                },
                "sortDefinition": {
                    "sort": [
                        {
                            "field": make_column_field(category_entity, category_col),
                            "direction": "Ascending",
                        }
                    ],
                    "isDefaultSort": False,
                },
            },
            "objects": objects,
            "visualContainerObjects": make_title_objects(title, subtitle),
            "drillFilterOtherVisuals": True,
        },
        "filterConfig": {
            "filters": [
                {
                    "name": make_filter_id(f"{visual_id}:{category_col}"),
                    "field": make_column_field(category_entity, category_col),
                    "type": "Categorical",
                },
                {
                    "name": make_filter_id(f"{visual_id}:city"),
                    "field": make_column_field("Dim_City", "city"),
                    "type": "Categorical",
                },
                {
                    "name": make_filter_id(f"{visual_id}:{measure_name}"),
                    "field": make_measure_field(measure_name),
                    "type": "Advanced",
                },
            ]
        },
    }


def make_yoy_matrix(
    visual_id: str,
    x: int,
    y: int,
    w: int,
    h: int,
    z: int,
) -> dict[str, Any]:
    measures = [
        "Avg Temperature (°C)",
        "YoY Temp Change (°C)",
        "Total Precipitation (mm)",
        "YoY Rain Change (%)",
    ]
    return {
        "$schema": SCHEMA_URL,
        "name": visual_id,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "pivotTable",
            "query": {
                "queryState": {
                    "Rows": {
                        "projections": [
                            {
                                "field": make_column_field("Dim_City", "city"),
                                "queryRef": "Dim_City.city",
                                "nativeQueryRef": "city",
                                "active": True,
                            }
                        ]
                    },
                    "Columns": {
                        "projections": [
                            {
                                "field": make_column_field("Dim_Date", "Year"),
                                "queryRef": "Dim_Date.Year",
                                "nativeQueryRef": "Year",
                                "active": True,
                            }
                        ]
                    },
                    "Values": {
                        "projections": [
                            {
                                "field": make_measure_field(m),
                                "queryRef": f"_Measures.{m}",
                                "nativeQueryRef": m,
                            }
                            for m in measures
                        ]
                    },
                },
                "sortDefinition": {
                    "sort": [
                        {
                            "field": make_column_field("Dim_City", "city"),
                            "direction": "Ascending",
                        }
                    ],
                    "isDefaultSort": True,
                },
            },
            "objects": {
                "grid": [
                    {
                        "properties": {
                            "gridVertical": make_literal_bool(False),
                            "gridHorizontal": make_literal_bool(True),
                            "gridHorizontalColor": make_literal_color(HAIRLINE_RULE),
                        }
                    }
                ],
                "columnHeaders": [
                    {
                        "properties": {
                            "fontColor": make_literal_color(SOFT_CHARCOAL),
                            "backColor": make_literal_color(WARM_IVORY),
                            "fontFamily": make_literal_str("Segoe UI"),
                            "fontSize": make_literal_num("9D"),
                        }
                    }
                ],
                "rowHeaders": [
                    {
                        "properties": {
                            "fontColor": make_literal_color(SOFT_CHARCOAL),
                            "backColor": make_literal_color(SOFT_PAPER),
                            "fontFamily": make_literal_str("Segoe UI"),
                            "fontSize": make_literal_num("9.5D"),
                        }
                    }
                ],
                "values": [
                    {
                        "properties": {
                            "fontColorPrimary": make_literal_color(SOFT_CHARCOAL),
                            "backColorPrimary": make_literal_color(SOFT_PAPER),
                            "backColorSecondary": make_literal_color(WARM_IVORY),
                            "fontFamily": make_literal_str("Segoe UI"),
                            "fontSize": make_literal_num("9.5D"),
                        }
                    }
                ],
                "subTotals": [
                    {
                        "properties": {
                            "rowSubtotals": make_literal_bool(False),
                            "columnSubtotals": make_literal_bool(False),
                        }
                    }
                ],
            },
            "visualContainerObjects": make_title_objects(
                "Year-over-Year Comparison (2024 vs. 2025)",
                "Short-term change in average temperature (°C) and total rainfall (mm)",
            ),
            "drillFilterOtherVisuals": True,
        },
        "filterConfig": {
            "filters": [
                {
                    "name": make_filter_id(f"{visual_id}:city"),
                    "field": make_column_field("Dim_City", "city"),
                    "type": "Categorical",
                },
                {
                    "name": make_filter_id(f"{visual_id}:Year"),
                    "field": make_column_field("Dim_Date", "Year"),
                    "type": "Categorical",
                },
            ]
        },
    }


def write_visual(visual: dict[str, Any]) -> None:
    vdir = VISUALS_DIR / visual["name"]
    vdir.mkdir(parents=True, exist_ok=True)
    path = vdir / "visual.json"
    path.write_text(json.dumps(visual, indent=2, ensure_ascii=False), encoding="utf-8")


def main() -> None:
    visuals = [
        # 1. Header textbox
        make_textbox(
            "p2000000000000000001",
            [
                [
                    {
                        "value": "INDIA URBAN CLIMATE ATLAS  ·  JANUARY 2024 – DECEMBER 2025",
                        "textStyle": {
                            "fontFamily": "Segoe UI",
                            "fontSize": "9pt",
                            "fontWeight": "bold",
                            "color": MUTED_SLATE,
                        },
                    }
                ],
                [
                    {
                        "value": "The Rhythm of India's Urban Climate",
                        "textStyle": {
                            "fontFamily": "Georgia",
                            "fontSize": "26pt",
                            "fontWeight": "bold",
                            "color": SOFT_CHARCOAL,
                        },
                    }
                ],
                [
                    {
                        "value": "Monthly temperature, rainfall and seasonal composition across four cities, 2024–2025.",
                        "textStyle": {
                            "fontFamily": "Segoe UI",
                            "fontSize": "10pt",
                            "fontStyle": "italic",
                            "color": MUTED_SLATE,
                        },
                    }
                ],
            ],
            x=40,
            y=24,
            w=1200,
            h=92,
            z=1,
        ),
        # 2. Top-right slicers (City, Year, Season)
        make_slicer("p2000000000000000002", "Dim_City", "city", x=1280, y=42, w=196, h=56, z=2),
        make_slicer("p2000000000000000003", "Dim_Date", "Year", x=1492, y=42, w=164, h=56, z=3),
        make_slicer("p2000000000000000004", "Dim_Date", "Season", x=1672, y=42, w=208, h=56, z=4),
        # 3. A. Monthly Temperature Analysis (Line Chart, 8-col upper left)
        make_multi_city_chart(
            visual_id="p2000000000000000010",
            visual_type="lineChart",
            category_entity="Dim_Date",
            category_col="Month Name",
            measure_name="Avg Temperature (°C)",
            title="Monthly Temperature Analysis",
            subtitle="Average temperature (°C) by month and city · calendar order",
            x=40,
            y=132,
            w=1120,
            h=416,
            z=5,
            show_data_labels=False,
        ),
        # 4. D. Year-over-Year Comparison (Matrix, 4-col upper right)
        make_yoy_matrix(
            visual_id="p2000000000000000011",
            x=1184,
            y=132,
            w=696,
            h=416,
            z=6,
        ),
        # 5. B. Monthly Rainfall Analysis (Clustered Column Chart, lower left)
        make_multi_city_chart(
            visual_id="p2000000000000000012",
            visual_type="clusteredColumnChart",
            category_entity="Dim_Date",
            category_col="Month Name",
            measure_name="Total Precipitation (mm)",
            title="Monthly Rainfall Analysis",
            subtitle="Total precipitation (mm) by month and city · monsoon peaks clearly visible",
            x=40,
            y=572,
            w=1020,
            h=432,
            z=7,
            show_data_labels=False,
        ),
        # 6. C. Seasonal Rainfall Distribution (100% Stacked Column Chart, lower right)
        make_multi_city_chart(
            visual_id="p2000000000000000013",
            visual_type="hundredPercentStackedColumnChart",
            category_entity="Dim_Date",
            category_col="Season",
            measure_name="Total Precipitation (mm)",
            title="Seasonal Rainfall Distribution",
            subtitle="City share of total precipitation (%) across meteorological seasons",
            x=1084,
            y=572,
            w=796,
            h=432,
            z=8,
            show_data_labels=True,
        ),
        # 7. Footer textbox
        make_textbox(
            "p2000000000000000099",
            [
                [
                    {
                        "value": (
                            "Source: Open-Meteo ERA5 reanalysis (~25–28 km grid). "
                            "Two-year comparison (2024 leap year vs. 2025) reflects short-term variability, "
                            "not a long-term climate trend. YoY metrics are blank for 2024."
                        ),
                        "textStyle": {
                            "fontFamily": "Segoe UI",
                            "fontSize": "8.5pt",
                            "fontStyle": "italic",
                            "color": MUTED_SLATE,
                        },
                    }
                ]
            ],
            x=40,
            y=1022,
            w=1840,
            h=30,
            z=9,
        ),
    ]

    for v in visuals:
        write_visual(v)

    print(f"Wrote {len(visuals)} visuals to {VISUALS_DIR}")


if __name__ == "__main__":
    main()
