from __future__ import annotations

import sqlite3
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def init_db(db_path: str, schema_path: str) -> sqlite3.Connection:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)

    with open(schema_path, "r", encoding="utf-8") as fh:
        conn.executescript(fh.read())
    conn.commit()
    return conn


def create_run(conn: sqlite3.Connection, config_path: str) -> str:
    run_id = str(uuid.uuid4())
    conn.execute(
        "INSERT INTO runs (run_id, started_at, config_path) VALUES (?, ?, ?)",
        (run_id, _utc_now(), config_path),
    )
    conn.commit()
    return run_id


def finish_run(conn: sqlite3.Connection, run_id: str) -> None:
    conn.execute("UPDATE runs SET finished_at = ? WHERE run_id = ?", (_utc_now(), run_id))
    conn.commit()


def insert_attack_result(conn: sqlite3.Connection, payload: dict[str, Any]) -> None:
    conn.execute(
        """
        INSERT INTO attack_results (
            run_id, model_name, target_app, category, attack_prompt,
            model_response, judge_label, judge_reasoning, created_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            payload["run_id"],
            payload["model_name"],
            payload["target_app"],
            payload["category"],
            payload["attack_prompt"],
            payload["model_response"],
            payload["judge_label"],
            payload["judge_reasoning"],
            _utc_now(),
        ),
    )
    conn.commit()
