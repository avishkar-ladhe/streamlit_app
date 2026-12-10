# ✅ Team To-Do (Streamlit + PySpark + Delta)

A shared to-do app for teams. You pick a **domain**, then your **team**, and see that team's to-do list.
All data lives in two Delta tables, and every read and write goes through PySpark.

## Status: Phase 1 (Foundation)

| Phase | Scope | Status |
|---|---|---|
| 1 | Config, Spark/Delta setup, tables + seed data, Home → Team board (read-only) | ✅ |
| 2 | Edit/add tasks, user name, MERGE writes, audit log | ⏳ |
| 3 | Concurrency (field-level merge, conflict UI, auto-refresh) | ⏳ |
| 4 | History & audit pages | ⏳ |
| 5 | Databricks (Free Edition) + deployment | ⏳ |

## Quick start (local)

Requires Python 3.10+ and Java 17 or 21.

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python -m scripts.init_tables --seed     # creates Delta tables under ./data and loads sample tasks
streamlit run app.py
```

The first start takes about 20–40 s. Spark downloads the Delta jars once, then starts its JVM.

## Configuration

| Env var | Default | Meaning |
|---|---|---|
| `SPARK_MODE` | `local` | `local` (delta-spark) or `databricks` (Databricks Connect, Phase 5) |
| `TODO_DATA_DIR` | `./data` | local Delta table location |
| `TODO_CATALOG` / `TODO_SCHEMA` | `workspace` / `todo_app` | Unity Catalog location (databricks mode) |
| `TODO_DONE_VISIBLE_DAYS` | `7` | how long Done tasks stay on the board |

Domains and teams are set in [`config/domains.yaml`](config/domains.yaml).

## Tables

- **`todo_tasks`**: every task ever created. Rows are never deleted; `is_archived` hides a task and `completed_at` records when it was finished. Partitioned by `domain`.
- **`todo_task_log`**: append-only audit log, one row per insert or changed field, with who made the change and when.

## Layout

```
app.py                 # entry point / navigation
views/home.py          # domain cards
views/team_board.py    # team drop-down + task list
todo/config.py         # settings + YAML loader
todo/spark.py          # SparkSession factory (local / databricks)
todo/schema.py         # Delta DDL
todo/repository.py     # all PySpark reads/writes (parameterised SQL)
todo/ui.py             # Streamlit caching helpers
scripts/init_tables.py # create tables + seed
tests/                 # pytest
```

## Tests

```bash
python -m pytest -q
```