# Architecture — Team To-Do App

## 1. High-Level Architecture

The application follows a layered architecture separating Streamlit UI views, business/concurrency logic, and PySpark/Delta data access.

```mermaid
flowchart LR
    subgraph UI["Presentation Layer (Streamlit)"]
        APP["app.py (st.navigation router)"]
        HOME["views/home.py (Domains)"]
        BOARD["views/team_board.py (Team Board)"]
        HIST["views/history.py (Phase 4)"]
        UIH["todo/ui.py (caching & formatting)"]
    end

    subgraph SVC["Service Layer (Phase 2–3)"]
        MERGE["todo/service.py (diff, validation, field-level merge)"]
    end

    subgraph DATA["Data Access Layer (PySpark)"]
        REPO["todo/repository.py (parameterised SQL, MERGE, appends)"]
        SPARK["todo/spark.py (SparkSession factory)"]
        SCHEMA["todo/schema.py (Delta DDL)"]
    end

    subgraph STORAGE["Storage (Delta Lake — 2 Tables)"]
        T1[("todo_tasks")]
        T2[("todo_task_log")]
    end

    CFG["config/domains.yaml + todo/config.py"] --> UI
    CFG --> DATA
    UI --> SVC
    UI --> REPO
    SVC --> REPO
    REPO --> SPARK
    SCHEMA --> SPARK
    SPARK --> T1
    SPARK --> T2
```

### Runtime Modes
One environment variable (`SPARK_MODE`) switches between local development and Databricks without changing query or table logic:

| Mode | Engine | Table Identifier Format | Use Case |
|---|---|---|---|
| `local` (default) | Local PySpark + `delta-spark` | ``delta.`/abs/path/data/todo_tasks` `` | Phases 1–4 development & testing |
| `databricks` | Databricks Connect (serverless) | `` `catalog`.`schema`.`todo_tasks` `` | Phase 5+ shared Databricks deployment |

## 2. Tech Stack

| Layer | Technology | Version / Notes |
|---|---|---|
| UI Framework | **Streamlit** | `>=1.40` (`st.navigation`, `st.data_editor`, `st.fragment`) |
| Language | **Python** | 3.12 recommended (3.10–3.13 supported by PySpark 4.0) |
| Data Engine | **PySpark** | `4.0.*` (requires Java 17 or 21 in local mode) |
| Table Format | **Delta Lake (`delta-spark`)** | `4.0.*` (ACID transactions, `MERGE INTO`, Change Data Feed) |
| DataFrames (UI boundary) | **pandas** + **pyarrow** | `pandas>=2.2,<3` (matches Databricks runtime & avoids pandas 3 CoW warnings), `pyarrow>=15` |
| Configuration | **PyYAML** + env vars | `config/domains.yaml` for domains & teams |
| Testing | **pytest** | `>=8` with isolated temporary Delta directories |
| Cloud Target | **Databricks** | Unity Catalog + Serverless Compute + Databricks Apps (Phase 5) |

## 3. Folder Structure

```text
streamlit_app/
├── app.py                   # Entry point & st.navigation router
├── views/                   # Streamlit page modules
│   ├── home.py              # Home page: domain cards with live task counts
│   ├── team_board.py        # Team selector dropdown, metrics, task table/editor
│   └── history.py           # (Phase 4) Historical tasks & per-task audit trail
├── todo/                    # Core Python package (UI-independent except ui.py)
│   ├── __init__.py
│   ├── config.py            # Env settings, table identifier resolution, YAML loader
│   ├── spark.py             # Thread-safe SparkSession factory (local | databricks)
│   ├── schema.py            # Idempotent Delta DDL for todo_tasks & todo_task_log
│   ├── repository.py        # All PySpark SQL reads, MERGE writes & log appends
│   ├── service.py           # (Phase 2–3) Diff engine, validation & field-level merge
│   └── ui.py                # Shared Streamlit caching (@st.cache_resource / cache_data) & icons
├── config/
│   └── domains.yaml         # Domain and team catalogue
├── scripts/
│   ├── __init__.py
│   └── init_tables.py       # CLI to create Delta tables and optionally seed sample data
├── tests/
│   └── test_phase1.py       # Unit & integration tests against local Delta tables
├── data/                    # (gitignored) Local Delta tables, warehouse & Derby files
├── requirements.txt         # Pinned Python dependencies
├── README.md                # Quick-start and configuration reference
├── prd.md                   # Product Requirements Document
├── architecture.md          # This document
├── design.md                # Detailed schema, UI & concurrency design
├── rules.md                 # AI & engineering rulebook
├── tasks.md                 # Phased task tracker
└── memory.md                # Project decisions & environment log
```

## 4. Key Architectural Decisions
1. **Two tables only:** `todo_tasks` (current + historical) and `todo_task_log` (append-only audit log). Domains and teams live in `config/domains.yaml` rather than a third table.
2. **PySpark for all reads and writes:** Keeps a single data-access path that uses Delta's ACID `MERGE INTO` for row updates and concurrent write protection.
3. **Explicit Save over auto-save:** Because each Delta write takes ~1–3 s, edits are batched in `st.data_editor` and persisted when the user clicks **Save**.
4. **Process-wide SparkSession:** Created once via `todo/spark.py` (with a lock) and cached in Streamlit via `@st.cache_resource` so page reruns do not restart the JVM.
5. **Parameterised SQL only:** All queries use Spark SQL named parameters (`args={...}`) to prevent SQL injection.
