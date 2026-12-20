"""Build all 11 approved visuals on PBIR Page 1 (Executive Overview).

Uses the exact Power BI Desktop-generated visualContainer/2.15.0 structures
from the 4 existing template visuals on Executive Overview:
  - a1b16c31b10031422105 (cardVisual)
  - a93becb5e3cc3d7a900e (clusteredColumnChart)
  - da36b56016d08d43e4d6 (tableEx)
  - ae24eeede14a76e1119b (advancedSlicerVisual)

Preserves the 4 existing visual folder IDs, leaves Pages 2 & 3 untouched,
and never modifies the semantic model, original PBIX, or backups.

Run from project root:
    C:\\Python314\\python.exe powerbi\\build_page1_executive_overview.py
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
    / "e96a58e15034b02a1107"
)
VISUALS_DIR = PAGE_DIR / "visuals"
SCHEMA_URL = (
    "https://developer.microsoft.com/json-schemas/fabric/item/report/"
    "definition/visualContainer/2.15.0/schema.json"
)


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


def make_card(
    visual_id: str,
    measure_name: str,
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
            "visualType": "cardVisual",
            "query": {
                "queryState": {
                    "Data": {
                        "projections": [
                            {
                                "field": make_measure_field(measure_name),
                                "queryRef": f"_Measures.{measure_name}",
                                "nativeQueryRef": measure_name,
                            }
                        ]
                    }
                },
                "sortDefinition": {"isDefaultSort": True},
            },
            "drillFilterOtherVisuals": True,
        },
        "filterConfig": {
            "filters": [
                {
                    "name": make_filter_id(f"{visual_id}:{measure_name}"),
                    "field": make_measure_field(measure_name),
                    "type": "Advanced",
                }
            ]
        },
    }


def make_category_measure_chart(
    visual_id: str,
    visual_type: str,
    category_entity: str,
    category_col: str,
    measure_name: str,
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
                            "field": make_measure_field(measure_name),
                            "direction": "Descending",
                        }
                    ],
                    "isDefaultSort": True,
                },
            },
            "drillFilterOtherVisuals": True,
        },
        "filterConfig": {
            "filters": [
                {
                    "name": make_filter_id(f"{visual_id}:{category_entity}.{category_col}"),
                    "field": make_column_field(category_entity, category_col),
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


def make_slicer(
    visual_id: str,
    entity: str,
    col: str,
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
            "visualType": "advancedSlicerVisual",
            "query": {
                "queryState": {
                    "Values": {
                        "projections": [
                            {
                                "field": make_column_field(entity, col),
                                "queryRef": f"{entity}.{col}",
                                "nativeQueryRef": col,
                            }
                        ]
                    }
                }
            },
            "drillFilterOtherVisuals": True,
        },
        "filterConfig": {
            "filters": [
                {
                    "name": make_filter_id(f"{visual_id}:{entity}.{col}"),
                    "field": make_column_field(entity, col),
                    "type": "Categorical",
                }
            ]
        },
    }


def make_scorecard_table(
    visual_id: str,
    x: int,
    y: int,
    w: int,
    h: int,
    z: int,
) -> dict[str, Any]:
    measures = [
        "Avg Temperature (°C)",
        "Total Precipitation (mm)",
        "Avg Humidity (%)",
        "Rainy Days",
        "City Rank - Avg Temperature",
        "City Rank - Total Rainfall",
    ]
    projections = [
        {
            "field": make_column_field("Dim_City", "city"),
            "queryRef": "Dim_City.city",
            "nativeQueryRef": "city",
        }
    ]
    filters = [
        {
            "name": make_filter_id(f"{visual_id}:Dim_City.city"),
            "field": make_column_field("Dim_City", "city"),
            "type": "Categorical",
        }
    ]
    for m in measures:
        projections.append(
            {
                "field": make_measure_field(m),
                "queryRef": f"_Measures.{m}",
                "nativeQueryRef": m,
            }
        )
        filters.append(
            {
                "name": make_filter_id(f"{visual_id}:{m}"),
                "field": make_measure_field(m),
                "type": "Advanced",
            }
        )

    return {
        "$schema": SCHEMA_URL,
        "name": visual_id,
        "position": {"x": x, "y": y, "z": z, "height": h, "width": w, "tabOrder": z},
        "visual": {
            "visualType": "tableEx",
            "query": {"queryState": {"Values": {"projections": projections}}},
            "drillFilterOtherVisuals": True,
        },
        "filterConfig": {"filters": filters},
    }


def write_visual(payload: dict[str, Any]) -> Path:
    v_dir = VISUALS_DIR / payload["name"]
    v_dir.mkdir(parents=True, exist_ok=True)
    out = v_dir / "visual.json"
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return out


def main() -> int:
    # Editorial Climate Atlas 1920x1080 grid (40 px side margins, 20 px gutters)
    visuals = [
        # 3 Slicers (top right) — preserves existing City slicer ID
        make_slicer("ae24eeede14a76e1119b", "Dim_City", "city", 1220, 36, 210, 72, 0),
        make_slicer("c1000000000000000001", "Dim_Date", "Year", 1446, 36, 174, 72, 1),
        make_slicer("c1000000000000000002", "Dim_Date", "Season", 1636, 36, 244, 72, 2),
        # 5 equal KPI Cards (y=132, h=116, w=352, gap=20) — preserves existing Avg Temp ID
        make_card("a1b16c31b10031422105", "Avg Temperature (°C)", 40, 132, 352, 116, 3),
        make_card("d1000000000000000001", "Total Precipitation (mm)", 412, 132, 352, 116, 4),
        make_card("d1000000000000000002", "Avg Humidity (%)", 784, 132, 352, 116, 5),
        make_card("d1000000000000000003", "Rainy Days", 1156, 132, 352, 116, 6),
        make_card("d1000000000000000004", "Extreme Event Candidates", 1528, 132, 352, 116, 7),
        # Asymmetric main focal band (7 cols + 5 cols) — preserves existing Column Chart ID
        make_category_measure_chart(
            "a93becb5e3cc3d7a900e",
            "clusteredColumnChart",
            "Dim_City",
            "city",
            "Total Precipitation (mm)",
            40,
            276,
            1064,
            414,
            8,
        ),
        make_category_measure_chart(
            "e1000000000000000001",
            "clusteredBarChart",
            "Dim_City",
            "city",
            "Avg Temperature (°C)",
            1124,
            276,
            756,
            414,
            9,
        ),
        # Full-width City Scorecard Table — preserves existing Table ID
        make_scorecard_table("da36b56016d08d43e4d6", 40, 718, 1840, 310, 10),
    ]

    for v in visuals:
        p = write_visual(v)
        print(f"  [OK] {v['name']} | {v['visual']['visualType']:<22} | ({v['position']['x']}, {v['position']['y']}, {v['position']['width']}x{v['position']['height']}) -> {p.name}")

    print(f"\nBuilt {len(visuals)} visuals on Executive Overview ({PAGE_DIR.name}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
