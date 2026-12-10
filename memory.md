# Project Memory (`memory.md`)

## Current Status
- **Status:** Phase 1 complete and verified; ready to begin Phase 2.
- **Last Updated:** `2026-12-10 02:42 PST` (`2026-12-10T10:42Z`)
- **Current Phase:** Phase 1 — Foundation (Completed) → Next: Phase 2 (User Identity, Editing & Audit Logging)
- **Repository:** `avishkar-ladhe/streamlit_app`
- **Active Branch:** `phase-1-foundation` (pushed to `origin/phase-1-foundation`)

---

## Project Context
Building a public, team-based To-Do web app in **Streamlit + Python + PySpark + Delta Lake (Databricks)**.
- Home page lists organizational **domains**; clicking a domain opens the **Team Board** with a **team dropdown** at the top.
- All data is stored in **two Delta tables** (`todo_tasks` for current + historical tasks, `todo_task_log` for timestamped audit logs), read and written exclusively via **PySpark**.
- Multi-user concurrency is handled with **field-level merge** (non-overlapping field edits combine; same-field conflicts are surfaced to the user).
- Work is delivered incrementally across 5 phases.

---

## Completed Tasks (Phase 1)
- [x] Repository setup, virtual environment, `requirements.txt`, and `.gitignore` updates
- [x] Domain & team catalogue in `config/domains.yaml` (4 placeholder domains, 9 teams)
- [x] `todo/config.py` (env config + local/Databricks table identifier switching)
- [x] `todo/spark.py` (thread-safe `SparkSession` factory for `local` and `databricks` modes)
- [x] `todo/schema.py` (Delta DDL for `todo_tasks` and `todo_task_log`)
- [x] `todo/repository.py` (parameterised board/summary reads + bulk insert with `INSERT` log rows)
- [x] `scripts/init_tables.py` (`--seed` creates tables and inserts 54 sample tasks)
- [x] `app.py`, `todo/ui.py`, `views/home.py`, `views/team_board.py`
- [x] `tests/test_phase1.py` — 4/4 tests passing
- [x] End-to-end browser verification on `http://localhost:8501` (zero errors/warnings)
- [x] Project documentation (`prd.md`, `architecture.md`, `rules.md`, `design.md`, `tasks.md`, `memory.md`)

---

## Important Decisions
1. **Two tables only:** `todo_tasks` and `todo_task_log`. Domains and teams live in `config/domains.yaml` rather than a 3rd SQL table.
2. **PySpark for all reads & writes:** Uses Delta Lake (`delta-spark` locally, Databricks Connect in Phase 5) so `MERGE INTO` works identically in both environments.
3. **Field-level merge concurrency:** Chosen over last-write-wins and full-row optimistic locking; relies on a `version` column + 3-way diff (`base`, `edited`, `latest`).
4. **Session identity (Phase 1–2):** User types name/email once per session (no password yet) to attribute audit log entries.
5. **Fixed columns:** Users edit cell values in fixed columns (`title`, `description`, `assignee`, `status`, `priority`, `due_date`) rather than modifying table schema dynamically.
6. **Accepted defaults:**
   - Statuses: `To Do`, `In Progress`, `Blocked`, `Done`.
   - Priorities: `Low`, `Medium`, `High`, `Critical`.
   - `Done` tasks stay on the active board for **7 days** (`TODO_DONE_VISIBLE_DAYS=7`), then appear only in History.
   - Soft-archive via `is_archived = true` (no hard deletes).
7. **Databricks Free Edition:** Confirmed free with no credit card (non-commercial use only; includes serverless compute, 1 2X-Small SQL warehouse, up to 3 Databricks Apps that auto-stop after 24 hours).

---

## Bugs, Issues & Environment Notes
1. **Pandas 3 deprecation warnings with PySpark 4.0 (Fixed):**
   - *Symptom:* `Pandas4Warning: The copy keyword is deprecated` during `sdf.toPandas()`.
   - *Fix:* Pinned `pandas>=2.2,<3` in `requirements.txt` (also matches Databricks runtimes).
2. **Windows native PySpark failure (Documented):**
   - *Symptom:* `FileNotFoundException: HADOOP_HOME and hadoop.home.dir are unset` (`winutils.exe` missing) on user's Windows PC, plus Python 3.14 installed globally.
   - *Workaround:* Recommended running inside WSL2 Ubuntu (Linux) with Python 3.12 and OpenJDK 21.
3. **WSL2 `pip install` hang on `/mnt/c` (Diagnosed):**
   - *Symptom:* `pip install` stuck for 20+ minutes unpacking `pyspark` (435 MB) with `load average: 1.05` and `96%` idle CPU.
   - *Cause:* Running inside `/mnt/c/...` (slow Windows↔WSL 9p filesystem bridge).
   - *Fix:* Clone and create `.venv` in Linux home (`~/streamlit_app`), not `/mnt/c/...`.

---

## Change Log
| Date (UTC) | Commit | Summary |
|---|---|---|
| 2026-12-10 | `ee0646c` | Initial repository commit |
| 2026-12-10 | `e0859ed` | Phase 1 foundation: config, Spark/Delta setup, tables + seed, Home & read-only Team Board, tests |
| 2026-12-10 | `1a1014d` | Added project documentation (`prd.md`, `architecture.md`, `rules.md`, `design.md`, `tasks.md`, `memory.md`) |

---

## Open Items / Next Steps
- Start **Phase 2**: session user name prompt, `todo/service.py`, Delta `MERGE INTO` updates, `Add task` form, editable `st.data_editor`, and per-field `todo_task_log` entries.
- Confirm whether usage is personal/learning (Databricks Free Edition OK) or commercial/work.
- Replace placeholder domains/teams in `config/domains.yaml` once real names are provided.
