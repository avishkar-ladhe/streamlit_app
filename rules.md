# Rules & Engineering Standards (`rules.md`)

This rulebook governs how AI assistants and developers build, modify, and review the **Team To-Do** app.

## 1. General Principles
- **Work in phases:** Never jump ahead to future phases unless explicitly asked. Finish, test, and verify the current phase before starting the next.
- **Keep it simple and readable:** Prefer small, focused modules and plain Python dataclasses over heavy abstractions or frameworks.
- **Never lose user data:**
  - Never hard-delete rows from `todo_tasks`; use `is_archived = true`.
  - Never silently overwrite another user's concurrent edit to the same field — detect and surface conflicts.
- **Preserve the two-table constraint:** Do not introduce a third database table. Static hierarchy (domains/teams) belongs in `config/domains.yaml`.
- **Single data path:** All database reads and writes must go through `todo/repository.py` using PySpark. Views must never execute raw SQL or import `pyspark` directly.
- **Update docs when decisions change:** Keep `tasks.md` and `memory.md` in sync after completing a phase or changing a design decision.

## 2. Architecture & Layering Rules
- **`views/`** contains only Streamlit layout, widget state, and calls to `todo/ui.py` / `todo/service.py`.
- **`todo/service.py`** holds pure business logic (diffing, validation, field-level merge) that can be unit-tested without starting Streamlit.
- **`todo/repository.py`** holds all Spark SQL queries and Delta writes.
- **`todo/config.py`** is the single source of truth for env vars, table identifiers, statuses, priorities, and YAML loading.
- **Environment parity:** Never hardcode local filesystem paths or Databricks catalog names in queries. Always use `settings.tasks_table` and `settings.log_table`.

## 3. SQL, PySpark & Delta Standards
- **Parameterised queries only:** Always pass user-supplied values via `spark.sql(..., args={...})`. Never interpolate user input with f-strings (f-strings are only allowed for trusted identifiers like `settings.tasks_table` and static column lists).
- **Timestamps in UTC:** Always generate timestamps with `todo.repository.utcnow()` (naive UTC matching `spark.sql.session.timeZone = UTC`).
- **Atomic writes & optimistic concurrency:**
  - Every task update must check `t.version = <expected_version>` in Delta `MERGE INTO` and increment `version` by 1.
  - Retry on Delta `ConcurrentModificationException` up to 3 times by re-reading and re-running the field-level merge.
- **Audit logging:** Every `INSERT`, `UPDATE`, `ARCHIVE`, and `CONFLICT` must append corresponding row(s) to `todo_task_log`.
- **Idempotent DDL:** `create_tables()` must remain safe to run repeatedly (`CREATE TABLE IF NOT EXISTS`).
- **Avoid Spark anti-patterns:** Keep `spark.sql.shuffle.partitions` low in local mode (`4`), clean up temporary views in `finally` blocks, and do not create multiple `SparkSession` instances.

## 4. Streamlit UI Standards
- **Cache wisely:**
  - Use `@st.cache_resource` for the SparkSession / `TaskRepository`.
  - Use short-TTL `@st.cache_data` for read queries, and always call `clear_data_cache()` after any write.
- **Explicit Save:** Do not trigger Delta writes on every cell edit; require an explicit button click (**Save changes**, **Add task**).
- **Shareable state:** Keep `domain` and `team` synced with `st.query_params` so URLs can be bookmarked or shared.
- **Clear feedback:** Show spinners during Spark startup and writes, and display clear success/warning/conflict banners after saves.

## 5. Python Coding Standards
- **Python version:** Target Python 3.12 (compatible with 3.10–3.13; avoid 3.14+ until PySpark officially supports it).
- **Type hints:** Use `from __future__ import annotations` and annotate function signatures.
- **Dependency pins:**
  - Keep `pyspark==4.0.*` and `delta-spark==4.0.*` aligned.
  - Keep `pandas>=2.2,<3` for PySpark 4.0 and Databricks runtime compatibility.
- **Secrets hygiene:** Never commit tokens, `.env` files, `.streamlit/secrets.toml`, or local `data/` tables.

## 6. Testing & Verification Rules
- Every phase must include `pytest` tests in `tests/` using an isolated `tmp_path_factory` Delta directory (never mutating `./data`).
- Test both happy paths and edge cases: SQL injection/quotes in inputs, archived/old-Done filtering, concurrent edits on different fields vs. same field, and audit log completeness.
- Before marking a phase complete:
  1. Run `python -m pytest -q` and ensure all tests pass.
  2. Verify the live Streamlit UI end-to-end with no runtime exceptions.
  3. Commit changes cleanly on a phase branch (e.g. `phase-2-editing`).
