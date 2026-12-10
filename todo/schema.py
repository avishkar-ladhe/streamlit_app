"""Delta table definitions for the two app tables."""

from __future__ import annotations

from pyspark.sql import SparkSession

from todo.config import Settings, get_settings

# Table 1: every task ever created (current + historical). Rows are never
# hard-deleted; `is_archived` hides a task, `completed_at` records completion.
TASKS_COLUMNS = """
    task_id       STRING    NOT NULL,
    domain        STRING    NOT NULL,
    team          STRING    NOT NULL,
    title         STRING    NOT NULL,
    description   STRING,
    assignee      STRING,
    status        STRING    NOT NULL,
    priority      STRING    NOT NULL,
    due_date      DATE,
    created_by    STRING    NOT NULL,
    created_at    TIMESTAMP NOT NULL,
    updated_by    STRING    NOT NULL,
    updated_at    TIMESTAMP NOT NULL,
    completed_at  TIMESTAMP,
    is_archived   BOOLEAN   NOT NULL,
    version       INT       NOT NULL
"""

# Table 2: append-only audit log, one row per inserted task / changed field.
LOG_COLUMNS = """
    log_id         STRING    NOT NULL,
    task_id        STRING    NOT NULL,
    domain         STRING    NOT NULL,
    team           STRING    NOT NULL,
    action         STRING    NOT NULL,
    field_name     STRING,
    old_value      STRING,
    new_value      STRING,
    changed_by     STRING    NOT NULL,
    changed_at     TIMESTAMP NOT NULL,
    version_after  INT
"""


def create_tables(spark: SparkSession, settings: Settings | None = None) -> None:
    """Create both Delta tables if they do not exist (idempotent)."""
    settings = settings or get_settings()
    if settings.spark_mode == "databricks":
        spark.sql(f"CREATE SCHEMA IF NOT EXISTS `{settings.catalog}`.`{settings.schema}`")

    spark.sql(
        f"""
        CREATE TABLE IF NOT EXISTS {settings.tasks_table} ({TASKS_COLUMNS})
        USING DELTA
        PARTITIONED BY (domain)
        TBLPROPERTIES ('delta.enableChangeDataFeed' = 'true')
        """
    )
    spark.sql(
        f"""
        CREATE TABLE IF NOT EXISTS {settings.log_table} ({LOG_COLUMNS})
        USING DELTA
        PARTITIONED BY (domain)
        """
    )
