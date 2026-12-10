# Product Requirements Document (PRD) — Team To-Do App

## 1. Product Overview
**Team To-Do** is a public, collaborative task-tracking web application built with **Streamlit**, **Python**, **PySpark**, and **Delta Lake (Databricks)**. It lets teams across multiple organizational domains view, create, and update their team's to-do items in real time while preserving complete task history and a field-level audit trail.

## 2. Problem Statement
Teams working across shared domains often track tasks in ad-hoc spreadsheets or chat threads, which leads to:
- **Overwritten edits** when two or more teammates update the same task simultaneously.
- **No historical visibility** once tasks are completed or removed from active boards.
- **No accountability** for who changed a task's status, assignee, or due date and when.
- **Fragmented navigation** when multiple teams share a single organization or workspace.

## 3. Goals & Target Users

### Target Users
- **Team Members (Contributors):** View their team's board, add tasks, update task fields (status, assignee, priority, due date, description), and resolve edit conflicts.
- **Team Leads / Managers:** Monitor open, blocked, and recently completed work across teams and domains, and inspect completion dates and change logs.
- **Platform / Data Admins:** Manage the domain/team catalogue (`config/domains.yaml`) and operate the Delta tables locally or on Databricks.

### Product Goals
1. **Simple two-step navigation:** Home page lists domains → clicking a domain opens the Team Board with a team dropdown at the top.
2. **Safe multi-user concurrency:** Simultaneous edits to different fields of the same task are merged automatically; conflicting edits to the same field are detected and resolved explicitly without silent data loss.
3. **Full history & auditability:** Every task ever created remains queryable (soft-archive, never hard-delete), and every insert/update/archive/conflict is logged with timestamp and author.
4. **Two-table SQL/Delta storage via PySpark:** All persistence lives in exactly two Delta tables (`todo_tasks` and `todo_task_log`), accessed exclusively through PySpark so the same codebase runs locally and on Databricks.
5. **Phased delivery:** Build incrementally across 5 verifiable phases.

## 4. Features

### 4.1 Home Page — Domain Directory (Phase 1 — Done)
- Displays all configured domains from `config/domains.yaml` as cards.
- Shows live per-domain counts: number of teams, open tasks, blocked tasks, and tasks completed in the last 7 days.
- Clicking **Open →** navigates to the Team Board for that domain.

### 4.2 Team Board — View & Navigation (Phase 1 — Done)
- Top bar displays the selected domain, a **Your team** dropdown, a **Refresh** button, and a **← All domains** button.
- Shareable URLs via query parameters (`?domain=<key>&team=<key>`).
- Summary metrics for `To Do`, `In Progress`, `Blocked`, and `Done (last 7d)`.
- Fixed-column task table: `Task` (title), `Description`, `Assignee`, `Status`, `Priority`, `Due`, `Last updated by`, `Updated (UTC)`.
- Done tasks remain visible on the board for 7 days (`TODO_DONE_VISIBLE_DAYS`), then move exclusively to History.

### 4.3 Task Creation, Editing & Audit Logging (Phase 2 — Planned)
- Lightweight session identity: user enters their name/email once per session (no password in Phase 1–2) so every change is attributed.
- Inline editing of fixed task columns via `st.data_editor` with an explicit **Save changes** action.
- **Add task** form for creating new tasks in the selected domain and team.
- Soft-archive action (`is_archived = true`) to hide tasks without deleting them.
- Automatic `completed_at` timestamp management (set when status transitions to `Done`, cleared if reopened).
- Every insert, field update, and archive appends structured rows to `todo_task_log`.

### 4.4 Multi-User Concurrency — Field-Level Merge (Phase 3 — Planned)
- Row versioning (`version` integer incremented on every write).
- Field-level merge on save:
  - Changes to **different columns** on the same task are merged cleanly.
  - Changes to the **same column** are flagged as conflicts and presented to the user (*Keep mine* / *Keep theirs*).
- Conditional Delta `MERGE INTO` (`WHEN MATCHED AND t.version = <read_version>`) with automatic re-read and retry (up to 3 attempts) on Delta `ConcurrentModificationException`.
- Periodic board auto-refresh (`st.fragment(run_every=...)`) so teammates see updates promptly.

### 4.5 History & Audit Trail (Phase 4 — Planned)
- Dedicated **History** page to browse completed and archived tasks.
- Filters by domain, team, status, assignee, and completion date range.
- Per-task audit timeline pulled from `todo_task_log` showing every field change, author, and timestamp.
- CSV export of filtered history.

### 4.6 Databricks Integration & Deployment (Phase 5 — Planned)
- Switchable `SPARK_MODE=databricks` using Databricks Connect (serverless) and Unity Catalog three-level table names (`catalog.schema.table`).
- Deployment to Databricks Apps (compatible with Databricks Free Edition for non-commercial use; production workspaces for commercial use).

## 5. Non-Functional Requirements
- **Zero hard deletes:** Tasks are archived, never removed from `todo_tasks`.
- **SQL safety:** All PySpark SQL queries use named parameters (`:param`) — never string interpolation of user input.
- **Performance expectations:** Initial local Spark startup takes ~15–40 s (cached via `st.cache_resource`); writes take ~1–3 s and are triggered explicitly on **Save**, not per keystroke.
- **Portability:** Identical repository/SQL code runs on local `delta-spark` and Databricks Delta tables.

## 6. Out of Scope (Current Roadmap)
- User-defined dynamic table columns (columns are fixed).
- Full enterprise RBAC / SSO authentication (can be layered later via Streamlit OIDC or Databricks Apps identity headers).
- Email/Slack notifications.
