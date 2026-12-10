# Project Memory (`memory.md`)

Persistent log of user preferences, architectural decisions, environment findings, and current repo state.

## 1. Confirmed User Decisions
- **Storage:** Databricks Delta tables (2 tables only: `todo_tasks` and `todo_task_log`).
- **Data access:** PySpark for **all** reads and writes (Delta `MERGE INTO` for updates).
- **Concurrency model:** **Field-level merge** — edits to different columns combine automatically; edits to the same column are flagged for user resolution.
- **User identity:** Lightweight name/email entered once per session (no password in early phases).
- **Domains & teams source:** `config/domains.yaml` (avoids needing a 3rd table).
- **Table columns:** Fixed schema; users edit cell values, not column definitions.
- **Defaults accepted by user ("use defaults"):**
  - Statuses: `To Do`, `In Progress`, `Blocked`, `Done`.
  - Priorities: `Low`, `Medium`, `High`, `Critical`.
  - Done tasks stay on the active board for **7 days** (`TODO_DONE_VISIBLE_DAYS=7`), then show only in History.
  - Soft-delete via `is_archived` (no hard deletes).
  - Placeholder domains/teams in `config/domains.yaml` (Data Engineering, Analytics, Machine Learning, Operations).
- **Deployment target:** Local for Phases 1–4; **Databricks Free Edition** (non-commercial) / Databricks Apps planned for Phase 5. Note: Free Edition apps auto-stop after 24 hours and have a daily serverless compute quota.

## 2. Current Repository State
- **GitHub repo:** `avishkar-ladhe/streamlit_app`
- **Active branch:** `phase-1-foundation` (pushed to `origin/phase-1-foundation`, PR not yet opened)
- **Completed phase:** Phase 1 (Foundation) — 4/4 pytest tests passing, end-to-end UI verified on `http://localhost:8501`.
- **Next phase:** Phase 2 (Editing, task creation, session user name, Delta `MERGE` writes, audit logging).

## 3. Environment & Troubleshooting Notes
- **pandas version pin:** Pinned `pandas>=2.2,<3` in `requirements.txt` because PySpark 4.0 emits pandas-3 `Pandas4Warning` on `copy=False`, and Databricks runtimes ship pandas 2.x.
- **Java requirement:** Local PySpark 4.0 + Delta 4.0 requires **Java 17 or 21** (tested with OpenJDK 21).
- **Windows native caveat:** Running PySpark directly on Windows fails without Hadoop `winutils.exe` (`HADOOP_HOME` unset). Also user's Windows PC had Python 3.14, which is newer than PySpark 4.0's tested range.
- **WSL2 caveat:** Always clone and create `.venv` inside the Linux filesystem (`~/streamlit_app`), **never** under `/mnt/c/...` — unpacking PySpark's 435 MB over the WSL 9p bridge stalls for 20+ minutes with load average ~1.0 and 0% CPU.

## 4. Open Items for Later Phases
- Confirm whether the project is personal/learning (Databricks Free Edition allowed) or commercial/work (requires paid workspace or 14-day trial).
- Collect real domain and team names when the user is ready to replace the placeholders in `config/domains.yaml`.
- For Phase 5: collect Databricks workspace URL, Unity Catalog `catalog.schema`, and secure token configuration.
