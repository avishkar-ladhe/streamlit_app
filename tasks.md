# Project Tasks (`tasks.md`)

Phased implementation tracker for the **Team To-Do** app.

---

## Phase 1: Foundation ✅ (Completed)
- [x] Define project layout and `requirements.txt` (`pyspark==4.0.*`, `delta-spark==4.0.*`, `streamlit`, `pandas>=2.2,<3`, `PyYAML`, `pytest`)
- [x] Create `config/domains.yaml` with placeholder domains & teams
- [x] Implement `todo/config.py` (env settings, local vs. Databricks table identifiers, YAML loader)
- [x] Implement `todo/spark.py` (thread-safe SparkSession factory supporting `local` and `databricks` modes)
- [x] Implement `todo/schema.py` (idempotent Delta DDL for `todo_tasks` and `todo_task_log`)
- [x] Implement `todo/repository.py` (parameterised reads for domain summary & team board, bulk insert with `INSERT` log rows)
- [x] Create `scripts/init_tables.py` (`--seed` populates 54 sample tasks)
- [x] Build `app.py`, `views/home.py` (domain cards) and `views/team_board.py` (team dropdown + read-only task table)
- [x] Add Phase 1 tests (`tests/test_phase1.py`) — 4/4 passing
- [x] Verify end-to-end UI flow in browser and push `phase-1-foundation` branch

---

## Phase 2: Editing, Task Creation & Audit Logging ⏳ (Next)
- [ ] Add session user identity widget (name/email prompt stored in `st.session_state["user"]`)
- [ ] Implement `todo/service.py` for row diffing and input validation
- [ ] Add `update_task` / `archive_task` using Delta `MERGE INTO` in `todo/repository.py`
- [ ] Automatically set/clear `completed_at` when `status` transitions to/from `Done`
- [ ] Write per-field `UPDATE` and `ARCHIVE` audit entries to `todo_task_log`
- [ ] Upgrade `views/team_board.py` to editable `st.data_editor` with explicit **Save changes** button
- [ ] Add **Add task** form on the Team Board
- [ ] Add Phase 2 unit & integration tests (`tests/test_phase2.py`)
- [ ] Verify edit/create/archive/log flows in browser

---

## Phase 3: Multi-User Concurrency (Field-Level Merge) ⏳
- [ ] Store base row snapshots (values + `version`) in `st.session_state` on board load
- [ ] Implement 3-way field-level merge (`base` vs. `edited` vs. `latest`) in `todo/service.py`
- [ ] Guard Delta `MERGE INTO` with `WHEN MATCHED AND t.version = :expected_version` and retry up to 3× on `ConcurrentModificationException`
- [ ] Log detected conflicts (`action = 'CONFLICT'`) to `todo_task_log`
- [ ] Build conflict resolution UI (*Keep mine* / *Keep theirs*) on `views/team_board.py`
- [ ] Add periodic board auto-refresh (`@st.fragment(run_every=...)`, paused while edits are unsaved)
- [ ] Add concurrency tests simulating two simultaneous editors (disjoint fields merged, same field flagged)

---

## Phase 4: History & Audit Trail ⏳
- [ ] Add repository queries for historical tasks (date range, domain, team, status, assignee) and per-task audit logs
- [ ] Build `views/history.py` and register it in `app.py` navigation
- [ ] Add per-task change timeline view reading from `todo_task_log`
- [ ] Add CSV export of filtered task history
- [ ] Add Phase 4 tests (`tests/test_phase4.py`)

---

## Phase 5: Databricks Integration & Deployment ⏳
- [ ] Add `databricks-connect` optional dependency and test `SPARK_MODE=databricks` against Databricks Free Edition
- [ ] Configure Unity Catalog `catalog.schema` tables and secrets handling (`.streamlit/secrets.toml` / env vars)
- [ ] Optimize Delta tables (`OPTIMIZE` / Z-order or Liquid Clustering by `domain, team`)
- [ ] Package `app.yaml` and deploy as a Databricks App
- [ ] Update `README.md` with Databricks deployment steps
