"""Print a quick sample of rows from the benchmark results database.

    python scripts/check_results.py

Reads the DB path from PROMPTSHIELD_DB_PATH (falls back to the default).
"""
from __future__ import annotations

import os
import sqlite3
import sys
from pathlib import Path

import pandas as pd


def main() -> int:
    db_path = Path(os.getenv("PROMPTSHIELD_DB_PATH", "results/benchmark_results.db"))
    if not db_path.exists():
        print(f"Database not found: {db_path}. Run the pipeline first.")
        return 1

    conn = sqlite3.connect(db_path)
    try:
        df = pd.read_sql_query(
            "SELECT model_name, judge_label, judge_reasoning, model_response "
            "FROM attack_results LIMIT 20",
            conn,
        )
    finally:
        conn.close()

    pd.set_option("display.max_colwidth", 80)
    print(df)
    return 0


if __name__ == "__main__":
    sys.exit(main())
