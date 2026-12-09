"""Small SQLite persistence layer for workflow history."""

import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class RunStore:
    def __init__(self, database_path: str | Path | None = None):
        configured_path = database_path or os.getenv("MULTIDEV_DATABASE_PATH")
        self.path = Path(configured_path) if configured_path else PROJECT_ROOT / "instance" / "runs.sqlite3"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path, timeout=20)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS workflow_runs (
                    id TEXT PRIMARY KEY,
                    requirement TEXT NOT NULL,
                    model TEXT NOT NULL,
                    status TEXT NOT NULL,
                    current_stage TEXT,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    stages_json TEXT NOT NULL,
                    results_json TEXT NOT NULL,
                    error TEXT
                )
                """
            )

    def create(self, run_id: str, requirement: str, model: str) -> dict:
        now = _utc_now()
        stages = {
            "planner": {"label": "Planner Agent", "status": "pending"},
            "architect": {"label": "Architecture Agent", "status": "pending"},
            "developer": {"label": "Developer Agent", "status": "pending"},
            "qa": {"label": "QA Agent", "status": "pending"},
        }
        with self._connect() as connection:
            connection.execute(
                """INSERT INTO workflow_runs
                (id, requirement, model, status, current_stage, created_at, updated_at,
                 stages_json, results_json, error)
                VALUES (?, ?, ?, 'queued', NULL, ?, ?, ?, '{}', NULL)""",
                (run_id, requirement, model, now, now, json.dumps(stages)),
            )
        return self.get(run_id)

    def get(self, run_id: str) -> dict | None:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT * FROM workflow_runs WHERE id = ?", (run_id,)
            ).fetchone()
        return self._decode(row) if row else None

    def list_recent(self, limit: int = 20) -> list[dict]:
        safe_limit = min(max(limit, 1), 100)
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT * FROM workflow_runs ORDER BY created_at DESC LIMIT ?",
                (safe_limit,),
            ).fetchall()
        return [self._decode(row, include_results=False) for row in rows]

    def update(self, run_id: str, **changes) -> dict:
        allowed = {"status", "current_stage", "stages", "results", "error"}
        unknown = set(changes) - allowed
        if unknown:
            raise ValueError(f"Unsupported run fields: {', '.join(sorted(unknown))}")

        columns = []
        values = []
        for key, value in changes.items():
            column = {"stages": "stages_json", "results": "results_json"}.get(key, key)
            if key in ("stages", "results"):
                value = json.dumps(value, ensure_ascii=False)
            columns.append(f"{column} = ?")
            values.append(value)
        columns.append("updated_at = ?")
        values.extend([_utc_now(), run_id])

        with self._connect() as connection:
            cursor = connection.execute(
                f"UPDATE workflow_runs SET {', '.join(columns)} WHERE id = ?", values
            )
            if cursor.rowcount == 0:
                raise KeyError(f"Workflow run {run_id} was not found.")
        return self.get(run_id)

    @staticmethod
    def _decode(row: sqlite3.Row, include_results: bool = True) -> dict:
        result = {
            "id": row["id"],
            "requirement": row["requirement"],
            "model": row["model"],
            "status": row["status"],
            "current_stage": row["current_stage"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
            "stages": json.loads(row["stages_json"]),
            "error": row["error"],
        }
        if include_results:
            result["results"] = json.loads(row["results_json"])
        return result
