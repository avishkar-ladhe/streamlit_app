"""Application settings and the domain/team catalogue.

Settings come from environment variables so the same code runs locally and on
Databricks:

    SPARK_MODE          local (default) | databricks
    TODO_DATA_DIR       local mode only: where Delta tables are stored (default ./data)
    TODO_CATALOG        databricks mode only: Unity Catalog catalog (default "workspace")
    TODO_SCHEMA         databricks mode only: schema/database (default "todo_app")
    TODO_DONE_VISIBLE_DAYS  how long Done tasks stay on the board (default 7)
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DOMAINS_FILE = PROJECT_ROOT / "config" / "domains.yaml"

STATUSES = ["To Do", "In Progress", "Blocked", "Done"]
PRIORITIES = ["Low", "Medium", "High", "Critical"]

TASKS_TABLE_NAME = "todo_tasks"
LOG_TABLE_NAME = "todo_task_log"


@dataclass(frozen=True)
class Team:
    key: str
    name: str


@dataclass(frozen=True)
class Domain:
    key: str
    name: str
    icon: str = "📁"
    description: str = ""
    teams: tuple[Team, ...] = field(default_factory=tuple)

    def team(self, key: str) -> Team | None:
        return next((t for t in self.teams if t.key == key), None)


@dataclass(frozen=True)
class Settings:
    spark_mode: str
    data_dir: Path
    catalog: str
    schema: str
    done_visible_days: int

    def table(self, name: str) -> str:
        """SQL identifier for a table, usable in spark.sql() and MERGE statements.

        Local mode uses path-based Delta tables (no metastore needed); Databricks
        mode uses Unity Catalog three-level names.
        """
        if self.spark_mode == "databricks":
            return f"`{self.catalog}`.`{self.schema}`.`{name}`"
        return f"delta.`{(self.data_dir / name).as_posix()}`"

    @property
    def tasks_table(self) -> str:
        return self.table(TASKS_TABLE_NAME)

    @property
    def log_table(self) -> str:
        return self.table(LOG_TABLE_NAME)


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    mode = os.getenv("SPARK_MODE", "local").strip().lower()
    if mode not in {"local", "databricks"}:
        raise ValueError(f"SPARK_MODE must be 'local' or 'databricks', got {mode!r}")
    return Settings(
        spark_mode=mode,
        data_dir=Path(os.getenv("TODO_DATA_DIR", PROJECT_ROOT / "data")).resolve(),
        catalog=os.getenv("TODO_CATALOG", "workspace"),
        schema=os.getenv("TODO_SCHEMA", "todo_app"),
        done_visible_days=int(os.getenv("TODO_DONE_VISIBLE_DAYS", "7")),
    )


def load_domains(path: Path = DOMAINS_FILE) -> list[Domain]:
    with open(path, encoding="utf-8") as fh:
        raw = yaml.safe_load(fh) or {}
    domains = []
    for d in raw.get("domains", []):
        teams = tuple(Team(key=t["key"], name=t.get("name", t["key"])) for t in d.get("teams", []))
        domains.append(
            Domain(
                key=d["key"],
                name=d.get("name", d["key"]),
                icon=d.get("icon", "📁"),
                description=d.get("description", ""),
                teams=teams,
            )
        )
    keys = [d.key for d in domains]
    if len(keys) != len(set(keys)):
        raise ValueError(f"Duplicate domain keys in {path}")
    return domains


def get_domain(key: str | None, domains: list[Domain] | None = None) -> Domain | None:
    if not key:
        return None
    return next((d for d in (domains or load_domains()) if d.key == key), None)
