"""Execute all SQL lesson scripts against SQLite and save verified CSV results.

Parses ``-- @name: <output_name>`` blocks from ``sql/01_*.sql`` .. ``sql/08_*.sql``,
runs each query read-only against ``data/india_urban_intelligence.db``, and saves
verified outputs under ``sql/results/<output_name>.csv``.

Run from the project root:
    .\\.venv\\Scripts\\python.exe sql\\run_queries.py
"""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path

import pandas as pd

PROJECT_DIR = Path(__file__).resolve().parents[1]
SQL_DIR = PROJECT_DIR / "sql"
RESULTS_DIR = SQL_DIR / "results"
DB_PATH = PROJECT_DIR / "data" / "india_urban_intelligence.db"

NAMED_QUERY_PATTERN = re.compile(
    r"--\s*@name:\s*([A-Za-z0-9_]+)\s*\r?\n(.*?;)",
    re.DOTALL,
)


def extract_named_queries(sql_text: str) -> list[tuple[str, str]]:
    """Return list of (query_name, sql_statement) pairs from a script."""
    return [(m.group(1).strip(), m.group(2).strip()) for m in NAMED_QUERY_PATTERN.finditer(sql_text)]


def main() -> int:
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"Database not found: {DB_PATH}. Run sql/setup_database.py first."
        )

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    sql_files = sorted(SQL_DIR.glob("[0-9][0-9]_*.sql"))

    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    total_queries = 0
    try:
        print("\n========== EXECUTING SQL SCRIPTS ==========")
        for sql_file in sql_files:
            text = sql_file.read_text(encoding="utf-8")
            queries = extract_named_queries(text)
            for name, statement in queries:
                df = pd.read_sql_query(statement, conn)
                out_path = RESULTS_DIR / f"{name}.csv"
                df.to_csv(out_path, index=False, encoding="utf-8-sig")
                print(f"  [OK] {sql_file.name} -> {name}.csv ({len(df)} rows x {len(df.columns)} cols)")
                total_queries += 1
    finally:
        conn.close()

    print(f"\nCompleted {total_queries} verified queries. Results saved in {RESULTS_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
