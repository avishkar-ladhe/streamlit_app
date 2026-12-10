"""Data access layer: every read/write against the Delta tables goes through here.

All SQL is parameterised (named `:params`) so user input is never concatenated
into queries. Phase 1 = reads + bulk insert (used for seeding); edits, MERGE and
concurrency handling arrive in Phases 2-3.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Iterable

import pandas as pd
from pyspark.sql import SparkSession

from todo.config import Settings, get_settings

BOARD_COLUMNS = [
    "task_id",
    "title",
    "description",
    "assignee",
    "status",
    "priority",
    "due_date",
    "updated_by",
    "updated_at",
    "completed_at",
    "version",
]


def utcnow() -> datetime:
    # Spark stores naive timestamps interpreted in the session time zone (UTC).
    return datetime.now(timezone.utc).replace(tzinfo=None, microsecond=0)


class TaskRepository:
    def __init__(self, spark: SparkSession, settings: Settings | None = None):
        self.spark = spark
        self.settings = settings or get_settings()

    # ------------------------------------------------------------------ reads
    def list_board_tasks(self, domain: str, team: str) -> pd.DataFrame:
        """Tasks shown on a team board: not archived, and either still open or
        completed within the last `done_visible_days` days."""
        cols = ", ".join(BOARD_COLUMNS)
        sdf = self.spark.sql(
            f"""
            SELECT {cols}
            FROM {self.settings.tasks_table}
            WHERE domain = :domain
              AND team = :team
              AND NOT is_archived
              AND (status <> 'Done'
                   OR completed_at >= current_timestamp() - make_interval(0, 0, 0, :days))
            ORDER BY
              CASE status WHEN 'Blocked' THEN 0 WHEN 'In Progress' THEN 1
                          WHEN 'To Do' THEN 2 ELSE 3 END,
              CASE priority WHEN 'Critical' THEN 0 WHEN 'High' THEN 1
                            WHEN 'Medium' THEN 2 ELSE 3 END,
              due_date NULLS LAST
            """,
            args={"domain": domain, "team": team, "days": self.settings.done_visible_days},
        )
        return sdf.toPandas()

    def domain_summary(self) -> dict[str, dict[str, int]]:
        """Open / done-this-week counts per domain for the home page."""
        rows = self.spark.sql(
            f"""
            SELECT domain,
                   SUM(CASE WHEN status <> 'Done' THEN 1 ELSE 0 END) AS open_tasks,
                   SUM(CASE WHEN status = 'Blocked' THEN 1 ELSE 0 END) AS blocked_tasks,
                   SUM(CASE WHEN status = 'Done'
                             AND completed_at >= current_timestamp() - INTERVAL 7 DAYS
                            THEN 1 ELSE 0 END) AS done_7d
            FROM {self.settings.tasks_table}
            WHERE NOT is_archived
            GROUP BY domain
            """
        ).collect()
        return {
            r["domain"]: {
                "open": int(r["open_tasks"] or 0),
                "blocked": int(r["blocked_tasks"] or 0),
                "done_7d": int(r["done_7d"] or 0),
            }
            for r in rows
        }

    def count_tasks(self) -> int:
        return self.spark.sql(f"SELECT COUNT(*) AS n FROM {self.settings.tasks_table}").first()["n"]

    # ----------------------------------------------------------------- writes
    def insert_tasks(self, tasks: Iterable[dict[str, Any]], user: str) -> int:
        """Bulk-insert new tasks and write one INSERT log row per task.

        Each dict needs domain, team, title, status, priority; other fields optional.
        """
        now = utcnow()
        task_rows, log_rows = [], []
        for t in tasks:
            created_at = t.get("created_at", now)
            status = t["status"]
            row = {
                "task_id": t.get("task_id") or str(uuid.uuid4()),
                "domain": t["domain"],
                "team": t["team"],
                "title": t["title"],
                "description": t.get("description"),
                "assignee": t.get("assignee"),
                "status": status,
                "priority": t["priority"],
                "due_date": t.get("due_date"),
                "created_by": t.get("created_by", user),
                "created_at": created_at,
                "updated_by": t.get("updated_by", user),
                "updated_at": t.get("updated_at", created_at),
                "completed_at": t.get("completed_at") if status == "Done" else None,
                "is_archived": bool(t.get("is_archived", False)),
                "version": 1,
            }
            task_rows.append(row)
            log_rows.append(
                {
                    "log_id": str(uuid.uuid4()),
                    "task_id": row["task_id"],
                    "domain": row["domain"],
                    "team": row["team"],
                    "action": "INSERT",
                    "field_name": None,
                    "old_value": None,
                    "new_value": row["title"],
                    "changed_by": row["created_by"],
                    "changed_at": row["created_at"],
                    "version_after": 1,
                }
            )
        if not task_rows:
            return 0
        self._append(self.settings.tasks_table, task_rows)
        self._append(self.settings.log_table, log_rows)
        return len(task_rows)

    def _append(self, table: str, rows: list[dict[str, Any]]) -> None:
        schema = self.spark.sql(f"SELECT * FROM {table} LIMIT 0").schema
        ordered = [tuple(r[f.name] for f in schema.fields) for r in rows]
        view = f"_append_{uuid.uuid4().hex}"
        self.spark.createDataFrame(ordered, schema).createOrReplaceTempView(view)
        try:
            self.spark.sql(f"INSERT INTO {table} SELECT * FROM {view}")
        finally:
            self.spark.catalog.dropTempView(view)
