# Project Tasks (`tasks.md`)

Structured task breakdown organized by functional area and delivery phase.

---

## 1. Project Setup & Environment (Phase 1 — Done ✅)
- [x] Initialize Python virtual environment and `requirements.txt` (`streamlit`, `pyspark==4.0.*`, `delta-spark==4.0.*`, `pandas>=2.2,<3`, `pyarrow`, `PyYAML`, `pytest`)
- [x] Configure `.gitignore` to exclude `.venv/`, `data/`, `metastore_db/`, `spark-warehouse/`, `derby.log`
- [x] Create `config/domains.yaml` with initial domains and teams
- [x] Implement `todo/config.py` (env var settings, local vs. Databricks table identifiers, YAML validation)
- [x] Implement `todo/spark.py` (thread-safe `SparkSession` factory supporting `local` and `databricks` modes)
- [x] Write `README.md` and project docs (`prd.md`, `architecture.md`, `rules.md`, `design.md`, `tasks.md`, `memory.md`)

## 2. Database Schema & Seeding (Phase 1 — Done ✅)
- [x] Implement `todo/schema.py` with idempotent Delta DDL for `todo_tasks` (partitioned by `domain`, Change Data Feed enabled) and `todo_task_log`
- [x] Implement `todo/repository.py` with parameterised read queries (`list_board_tasks`, `domain_summary`, `count_tasks`) and `insert_tasks` (with `INSERT` audit rows)
- [x] Build `scripts/init_tables.py` CLI with `--seed` option (54 sample tasks across all domains/teams)

## 3. Navigation & Read-Only UI (Phase 1 — Done ✅)
- [x] Implement `app.py` with `st.navigation` router
- [x] Implement `todo/ui.py` (`@st.cache_resource` for Spark/repo, `@st.cache_data` for short-TTL reads, status/priority badges)
- [x] Build `views/home.py` (3-column domain cards with live open/blocked/done counts)
- [x] Build `views/team_board.py` (team selector dropdown, shareable `?domain=&team=` URL params, 4 KPI metrics, read-only task table)
- [x] Add Phase 1 test suite (`tests/test_phase1.py`) and verify end-to-end in browser

---

## 4. Authentication / User Identity (Phase 2 — Planned ⏳)
- [ ] Add sidebar user-identity component prompting for name/email once per session (`st.session_state["user"]`)
- [ ] Gate write actions (**Add task**, **Save changes**, **Archive**) until a valid user name/email is set
- [ ] (Phase 5 optional) Support Databricks Apps / OIDC user identity headers when deployed

## 5. Task Creation, Inline Editing & Audit Logging (Phase 2 — Planned ⏳)
- [ ] Create `todo/service.py` for input validation and row-level diffing against loaded data
- [ ] Implement `update_tasks` and `archive_task` using Delta `MERGE INTO` in `todo/repository.py`
- [ ] Handle `completed_at` transitions automatically (set UTC timestamp on `status -> Done`, clear if reopened)
- [ ] Append per-field `UPDATE` and `ARCHIVE` entries to `todo_task_log`
- [ ] Replace read-only `st.dataframe` with editable `st.data_editor` + explicit **Save changes** button in `views/team_board.py`
- [ ] Add **Add task** form on `views/team_board.py`
- [ ] Add Phase 2 unit & integration tests (`tests/test_phase2.py`) and verify in browser

## 6. Concurrency & Field-Level Merge (Phase 3 — Planned ⏳)
- [ ] Snapshot loaded rows (field values + `version`) into `st.session_state` on board load
- [ ] Implement 3-way field-level merge (`base` vs. `edited` vs. `latest`) in `todo/service.py`
- [ ] Guard Delta `MERGE INTO` with `WHEN MATCHED AND t.version = :expected_version` and increment `version = t.version + 1`
- [ ] Add retry loop (up to 3 retries) for Delta `ConcurrentModificationException`
- [ ] Log field conflicts (`action = 'CONFLICT'`) in `todo_task_log`
- [ ] Build Conflict Resolution panel in `views/team_board.py` (*Keep mine* / *Keep theirs* per conflicting field)
- [ ] Wrap board display in `@st.fragment(run_every="30s")` for auto-refresh (paused while unsaved edits exist)
- [ ] Add Phase 3 concurrency tests simulating 2 simultaneous users (`tests/test_phase3.py`)

## 7. Historical Tasks & Audit Trail (Phase 4 — Planned ⏳)
- [ ] Add repository queries for historical/completed/archived tasks and per-task log history
- [ ] Create `views/history.py` and register in `app.py` navigation
- [ ] Add filters: domain, team, status, assignee, completion date range
- [ ] Add per-task audit timeline displaying `todo_task_log` entries
- [ ] Add CSV export button for filtered history
- [ ] Add Phase 4 tests (`tests/test_phase4.py`)

## 8. Databricks Integration & Deployment (Phase 5 — Planned ⏳)
- [ ] Add `databricks-connect` setup and verify `SPARK_MODE=databricks` with Unity Catalog (`catalog.schema.table`)
- [ ] Configure secrets via `.streamlit/secrets.toml` / environment variables
- [ ] Add Delta maintenance helpers (`OPTIMIZE` / Z-order by `domain, team`)
- [ ] Create `app.yaml` and deploy to Databricks Apps (Free Edition or team workspace)
- [ ] Document deployment and operations in `README.md`
