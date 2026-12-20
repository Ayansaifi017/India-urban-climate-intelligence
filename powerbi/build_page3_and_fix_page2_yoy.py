"""Fix Page 2 YoY comparison visual and build Page 3 (City Comparison & Extreme Weather).

Preserves Page 1 untouched, preserves all existing page IDs, theme, and
semantic model relationships/measures.

Run from project root:
    python powerbi/build_page3_and_fix_page2_yoy.py
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

PROJECT_DIR = Path(__file__).resolve().parents[1]
PAGES_DIR = (
    PROJECT_DIR
    / "powerbi"
    / "india_urban_weather.Report"
    / "definition"
    / "pages"
)
PAGE2_YOY_PATH = (
    PAGES_DIR / "a1b2c3d4e5f607182930" / "visuals" / "p2000000000000000011" / "visual.json"
)
PAGE3_VISUALS_DIR = PAGES_DIR / "b2c3d4e5f60718293041" / "visuals"
SCHEMA_URL = (
    "https://developer.microsoft.com/json-schemas/fabric/item/report/"
    "definition/visualContainer/2.15.0/schema.json"
)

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


def make_agg_column_field(
    entity: str, property_name: str, function: int = 0
) -> dict[str, Any]:
    # function: 0 = Sum, 1 = Average, 2 = Count
    return {
        "Aggregation": {
            "Expression": {"Column": {"Expression": {"SourceRef": {"Entity": entity}}, "Property": property_name}},
            "Function": function,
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


def build_page2_yoy_table() -> dict[str, Any]:
    """Single-row-per-city tableEx filtered to Year=2025 so Prev Year=2024 and Current=2025."""
    columns = [
        ("Dim_City", "city", "City", False),
        ("_Measures", "Prev Year Avg Temp (°C)", "2024 Avg Temp (°C)", True),
        ("_Measures", "Avg Temperature (°C)", "2025 Avg Temp (°C)", True),
        ("_Measures", "YoY Temp Change (°C)", "YoY Temp Change (°C)", True),
        ("_Measures", "Prev Year Precipitation (mm)", "2024 Total Precip (mm)", True),
        ("_Measures", "Total Precipitation (mm)", "2025 Total Precip (mm)", True),
        ("_Measures", "YoY Rain Change (%)", "YoY Rain Change (%)", True),
    ]
    projections = []
    for entity, prop, display, is_measure in columns:
        projections.append(
            {
                "field": make_measure_field(prop, entity) if is_measure else make_column_field(entity, prop),
                "queryRef": f"{entity}.{prop}",
                "nativeQueryRef": display,
            }
        )

    return {
        "$schema": SCHEMA_URL,
        "name": "p2000000000000000011",
        "position": {"x": 1184, "y": 132, "z": 6, "height": 416, "width": 696, "tabOrder": 6},
        "visual": {
            "visualType": "tableEx",
            "query": {
                "queryState": {"Values": {"projections": projections}},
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
                "total": [{"properties": {"totals": make_literal_bool(False)}}],
            },
            "visualContainerObjects": make_title_objects(
                "Year-over-Year Comparison (2024 vs. 2025)",
                "Each city once · Prev Year = 2024, Current = 2025 (filtered to 2025)",
            ),
            "drillFilterOtherVisuals": True,
        },
        "filterConfig": {
            "filters": [
                {
                    "name": make_filter_id("p2000000000000000011:year2025"),
                    "field": make_column_field("Dim_Date", "Year"),
                    "type": "Categorical",
                    "filter": {
                        "Version": 2,
                        "From": [{"Name": "d", "Entity": "Dim_Date", "Type": 0}],
                        "Where": [
                            {
                                "Condition": {
                                    "In": {
                                        "Expressions": [
                                            {"Column": {"Expression": {"SourceRef": {"Source": "d"}}, "Property": "Year"}}
                                        ],
                                        "Values": [[{"Literal": {"Value": "2025L"}}]],
                                    }
                                }
                            }
                        ],
                    },
                    "howCreated": "User",
                }
            ]
        },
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
    visual_id: str, entity: str, column: str, x: int, y: int, w: int, h: int, z: int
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


def build_page3_visuals() -> list[dict[str, Any]]:
    # 1. Header
    header = make_textbox(
        "p3000000000000000001",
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
                    "value": "Where Weather Becomes Extreme",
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
                    "value": (
                        "A closer look at statistical weather-event candidates and prevailing wind "
                        "patterns across four Indian cities, 2024–2025."
                    ),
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
        w=1220,
        h=92,
        z=1,
    )

    # 2. Slicers
    s_city = make_slicer("p3000000000000000002", "Dim_City", "city", x=1280, y=42, w=196, h=56, z=2)
    s_year = make_slicer("p3000000000000000003", "Dim_Date", "Year", x=1492, y=42, w=164, h=56, z=3)
    s_season = make_slicer("p3000000000000000004", "Dim_Date", "Season", x=1672, y=42, w=208, h=56, z=4)

    # 3. Visual 1: Extreme Weather Candidates by City and Type (Clustered Bar Chart)
    v_city_type = {
        "$schema": SCHEMA_URL,
        "name": "p3000000000000000010",
        "position": {"x": 40, "y": 132, "z": 5, "height": 416, "width": 1080, "tabOrder": 5},
        "visual": {
            "visualType": "clusteredBarChart",
            "query": {
                "queryState": {
                    "Category": {
                        "projections": [
                            {
                                "field": make_column_field("Dim_City", "city"),
                                "queryRef": "Dim_City.city",
                                "nativeQueryRef": "city",
                                "active": True,
                            }
                        ]
                    },
                    "Series": {
                        "projections": [
                            {
                                "field": make_column_field("Fact_ExtremeEvents", "event_type"),
                                "queryRef": "Fact_ExtremeEvents.event_type",
                                "nativeQueryRef": "event_type",
                                "active": True,
                            }
                        ]
                    },
                    "Y": {
                        "projections": [
                            {
                                "field": make_measure_field("Extreme Event Candidates"),
                                "queryRef": "_Measures.Extreme Event Candidates",
                                "nativeQueryRef": "Extreme Event Candidates",
                            }
                        ]
                    },
                },
                "sortDefinition": {
                    "sort": [
                        {
                            "field": make_measure_field("Extreme Event Candidates"),
                            "direction": "Descending",
                        }
                    ],
                    "isDefaultSort": True,
                },
            },
            "objects": {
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
            },
            "visualContainerObjects": make_title_objects(
                "Extreme Weather Candidates by City & Type",
                "Hourly rule-based / statistical candidates · not confirmed severe events",
            ),
            "drillFilterOtherVisuals": True,
        },
        "filterConfig": {
            "filters": [
                {
                    "name": make_filter_id("p3000000000000000010:city"),
                    "field": make_column_field("Dim_City", "city"),
                    "type": "Categorical",
                },
                {
                    "name": make_filter_id("p3000000000000000010:event_type"),
                    "field": make_column_field("Fact_ExtremeEvents", "event_type"),
                    "type": "Categorical",
                },
            ]
        },
    }

    # 4. Visual 2: Extreme Weather Candidates by Season (Stacked Column Chart)
    v_season = {
        "$schema": SCHEMA_URL,
        "name": "p3000000000000000011",
        "position": {"x": 1144, "y": 132, "z": 6, "height": 416, "width": 736, "tabOrder": 6},
        "visual": {
            "visualType": "columnChart",
            "query": {
                "queryState": {
                    "Category": {
                        "projections": [
                            {
                                "field": make_column_field("Dim_Date", "Season"),
                                "queryRef": "Dim_Date.Season",
                                "nativeQueryRef": "Season",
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
                                "field": make_measure_field("Extreme Event Candidates"),
                                "queryRef": "_Measures.Extreme Event Candidates",
                                "nativeQueryRef": "Extreme Event Candidates",
                            }
                        ]
                    },
                },
                "sortDefinition": {
                    "sort": [
                        {
                            "field": make_column_field("Dim_Date", "Season"),
                            "direction": "Ascending",
                        }
                    ],
                    "isDefaultSort": False,
                },
            },
            "objects": {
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
            },
            "visualContainerObjects": make_title_objects(
                "Extreme Weather Candidates by Season",
                "Meteorological season order · Winter, Pre-monsoon, Monsoon, Post-monsoon",
            ),
            "drillFilterOtherVisuals": True,
        },
        "filterConfig": {
            "filters": [
                {
                    "name": make_filter_id("p3000000000000000011:season"),
                    "field": make_column_field("Dim_Date", "Season"),
                    "type": "Categorical",
                },
                {
                    "name": make_filter_id("p3000000000000000011:city"),
                    "field": make_column_field("Dim_City", "city"),
                    "type": "Categorical",
                },
            ]
        },
    }

    # 5. Visual 3: Wind Direction Distribution (Horizontal Bar, Calm excluded)
    v_wind = {
        "$schema": SCHEMA_URL,
        "name": "p3000000000000000012",
        "position": {"x": 40, "y": 572, "z": 7, "height": 432, "width": 760, "tabOrder": 7},
        "visual": {
            "visualType": "clusteredBarChart",
            "query": {
                "queryState": {
                    "Category": {
                        "projections": [
                            {
                                "field": make_column_field("Fact_WindDistribution", "wind_direction_compass"),
                                "queryRef": "Fact_WindDistribution.wind_direction_compass",
                                "nativeQueryRef": "wind_direction_compass",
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
                                "field": make_agg_column_field("Fact_WindDistribution", "pct_of_non_calm_hours", 0),
                                "queryRef": "Sum(Fact_WindDistribution.pct_of_non_calm_hours)",
                                "nativeQueryRef": "% of Non-Calm Hours",
                            }
                        ]
                    },
                },
                "sortDefinition": {
                    "sort": [
                        {
                            "field": make_column_field("Fact_WindDistribution", "wind_direction_compass"),
                            "direction": "Ascending",
                        }
                    ],
                    "isDefaultSort": False,
                },
            },
            "objects": {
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
            },
            "visualContainerObjects": make_title_objects(
                "Wind Direction Distribution (% Non-Calm)",
                "Full 2024–2025 study period · compass order · Calm excluded",
            ),
            "drillFilterOtherVisuals": True,
        },
        "filterConfig": {
            "filters": [
                {
                    "name": make_filter_id("p3000000000000000012:exclude_calm"),
                    "field": make_column_field("Fact_WindDistribution", "wind_direction_compass"),
                    "type": "Categorical",
                    "filter": {
                        "Version": 2,
                        "From": [{"Name": "w", "Entity": "Fact_WindDistribution", "Type": 0}],
                        "Where": [
                            {
                                "Condition": {
                                    "Not": {
                                        "Expression": {
                                            "In": {
                                                "Expressions": [
                                                    {
                                                        "Column": {
                                                            "Expression": {"SourceRef": {"Source": "w"}},
                                                            "Property": "wind_direction_compass",
                                                        }
                                                    }
                                                ],
                                                "Values": [[{"Literal": {"Value": "'Calm'"}}]],
                                            }
                                        }
                                    }
                                }
                            }
                        ],
                    },
                    "howCreated": "User",
                }
            ]
        },
    }

    # 6. Visual 4: Extreme Event Detail Table
    detail_cols = [
        ("Dim_City", "city", "City"),
        ("Fact_ExtremeEvents", "time", "Date / Time"),
        ("Fact_ExtremeEvents", "event_type", "Event Type"),
        ("Fact_ExtremeEvents", "observed_value", "Observed"),
        ("Fact_ExtremeEvents", "unit", "Unit"),
        ("Fact_ExtremeEvents", "trigger_rule", "Trigger Rule"),
    ]
    v_detail = {
        "$schema": SCHEMA_URL,
        "name": "p3000000000000000013",
        "position": {"x": 824, "y": 572, "z": 8, "height": 432, "width": 1056, "tabOrder": 8},
        "visual": {
            "visualType": "tableEx",
            "query": {
                "queryState": {
                    "Values": {
                        "projections": [
                            {
                                "field": make_column_field(e, c),
                                "queryRef": f"{e}.{c}",
                                "nativeQueryRef": label,
                            }
                            for e, c, label in detail_cols
                        ]
                    }
                },
                "sortDefinition": {
                    "sort": [
                        {
                            "field": make_column_field("Fact_ExtremeEvents", "time"),
                            "direction": "Descending",
                        }
                    ],
                    "isDefaultSort": False,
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
                "values": [
                    {
                        "properties": {
                            "fontColorPrimary": make_literal_color(SOFT_CHARCOAL),
                            "backColorPrimary": make_literal_color(SOFT_PAPER),
                            "backColorSecondary": make_literal_color(WARM_IVORY),
                            "fontFamily": make_literal_str("Segoe UI"),
                            "fontSize": make_literal_num("9D"),
                        }
                    }
                ],
                "total": [{"properties": {"totals": make_literal_bool(False)}}],
            },
            "visualContainerObjects": make_title_objects(
                "Extreme Event Candidates — Detail Log",
                "Hourly observations flagged by rule-based / IQR thresholds (most recent first)",
            ),
            "drillFilterOtherVisuals": True,
        },
        "filterConfig": {
            "filters": [
                {
                    "name": make_filter_id("p3000000000000000013:city"),
                    "field": make_column_field("Dim_City", "city"),
                    "type": "Categorical",
                }
            ]
        },
    }

    # 7. Footer
    footer = make_textbox(
        "p3000000000000000099",
        [
            [
                {
                    "value": (
                        "Source: Open-Meteo ERA5 reanalysis (~25–28 km grid). Extreme-weather records are "
                        "statistical/rule-based hourly candidates, not confirmed severe events or official warnings. "
                        "IQR outliers are not automatically errors. Wind distribution reflects the full 2024–2025 period "
                        "(Calm hours excluded)."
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
    )

    return [header, s_city, s_year, s_season, v_city_type, v_season, v_wind, v_detail, footer]


def main() -> None:
    # Part A: update Page 2 YoY visual in-place
    PAGE2_YOY_PATH.write_text(
        json.dumps(build_page2_yoy_table(), indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"Updated Page 2 YoY table: {PAGE2_YOY_PATH}")

    # Part B: write Page 3 visuals
    visuals = build_page3_visuals()
    for v in visuals:
        vdir = PAGE3_VISUALS_DIR / v["name"]
        vdir.mkdir(parents=True, exist_ok=True)
        (vdir / "visual.json").write_text(
            json.dumps(v, indent=2, ensure_ascii=False), encoding="utf-8"
        )
    print(f"Wrote {len(visuals)} visuals to {PAGE3_VISUALS_DIR}")


if __name__ == "__main__":
    main()
