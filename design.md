# Detailed Design — Team To-Do App

## 1. User Flows & Wireframes

### Flow 1: Home → Team Board (Phase 1)
1. User opens `/` (`views/home.py`).
2. App renders a 3-column grid of **Domain Cards** loaded from `config/domains.yaml` enriched with live counts (`teams`, `open`, `blocked`, `done (7d)`).
3. User clicks **Open →** on a domain card → `st.session_state["domain"]` is set and app navigates to `/board?domain=<domain_key>`.
4. On `/board` (`views/team_board.py`), user picks their team from the **Your team** dropdown → URL updates to `?domain=<domain_key>&team=<team_key>`.
5. Board displays 4 status KPI metrics (`To Do`, `In Progress`, `Blocked`, `Done (last 7d)`) and the team's task table sorted by:
   - Status urgency (`Blocked` → `In Progress` → `To Do` → `Done`)
   - Priority (`Critical` → `High` → `Medium` → `Low`)
   - Due date (`NULLS LAST`)

### Flow 2: Identity, Add Task & Inline Edit (Phase 2)
1. Sidebar (or top banner) prompts for **Your name / email** once per session (`st.session_state["user"]`). Editing and adding tasks require a non-empty name.
2. **Add task** expander/form above the board accepts: `Title` (required), `Description`, `Assignee`, `Status` (default `To Do`), `Priority` (default `Medium`), `Due date`.
3. Task table uses `st.data_editor` with editable columns (`title`, `description`, `assignee`, `status`, `priority`, `due_date`, plus an `Archive` checkbox) and read-only metadata (`updated_by`, `updated_at`).
4. User clicks **Save changes** → service diffs edited DataFrame against the session's base snapshot → repository writes via Delta `MERGE INTO` and appends `todo_task_log` rows → cache cleared → board reloads.

### Flow 3: Concurrent Edits & Conflict Resolution (Phase 3)
1. When the board loads, a **base snapshot** (`dict[task_id, RowSnapshot]` including `version`) is stored in `st.session_state`.
2. On **Save changes**, only fields where `edited_value != base_value` are considered changed by this user.
3. For each modified task, the repository fetches the **latest row** from `todo_tasks`:
   - If `latest.field == base.field`: safe to apply (`edited_value`).
   - If `latest.field == edited_value`: already matches (no-op).
   - If `latest.field != base.field` and `latest.field != edited_value`: **conflict**.
4. Non-conflicting fields are written immediately with `MERGE INTO ... WHEN MATCHED AND t.version = :read_version THEN UPDATE SET ..., version = t.version + 1`.
5. If 0 rows matched or Delta raises `ConcurrentModificationException`, re-read and retry up to 3 times.
6. Conflicting fields are **not** overwritten; they are logged as `action = 'CONFLICT'` and displayed in a conflict panel showing `Field`, `Your value`, `Latest value (by <user>)` with **Keep mine** / **Keep theirs** buttons.

### Flow 4: History & Audit Trail (Phase 4)
1. User navigates to **History** (`views/history.py`).
2. Filters: Domain, Team, Status (including `Done` and `Archived`), Assignee, Completed date range.
3. Selecting a task opens its full chronological audit log from `todo_task_log`.
4. **Export CSV** button downloads the filtered result set.

## 2. Data Model (Delta Lake — 2 Tables)

### Table 1: `todo_tasks`
Partitioned by `domain`, with `delta.enableChangeDataFeed = true`.

| Column | Type | Nullable | Description |
|---|---|---|---|
| `task_id` | `STRING` | No | UUID v4 primary key |
| `domain` | `STRING` | No | Domain key from `config/domains.yaml` (partition column) |
| `team` | `STRING` | No | Team key from `config/domains.yaml` |
| `title` | `STRING` | No | Short task summary |
| `description` | `STRING` | Yes | Detailed task notes |
| `assignee` | `STRING` | Yes | Person responsible |
| `status` | `STRING` | No | `To Do` \| `In Progress` \| `Blocked` \| `Done` |
| `priority` | `STRING` | No | `Low` \| `Medium` \| `High` \| `Critical` |
| `due_date` | `DATE` | Yes | Target completion date |
| `created_by` | `STRING` | No | Creator name/email |
| `created_at` | `TIMESTAMP` | No | Creation time (UTC) |
| `updated_by` | `STRING` | No | Last editor name/email |
| `updated_at` | `TIMESTAMP` | No | Last update time (UTC) |
| `completed_at` | `TIMESTAMP` | Yes | Set when status → `Done`; cleared if reopened |
| `is_archived` | `BOOLEAN` | No | Soft-delete flag (default `false`) |
| `version` | `INT` | No | Starts at `1`; incremented by 1 on every update |

### Table 2: `todo_task_log`
Append-only audit trail, partitioned by `domain`. One row per insert or per changed field.

| Column | Type | Nullable | Description |
|---|---|---|---|
| `log_id` | `STRING` | No | UUID v4 |
| `task_id` | `STRING` | No | References `todo_tasks.task_id` |
| `domain` | `STRING` | No | Domain key (partition column) |
| `team` | `STRING` | No | Team key |
| `action` | `STRING` | No | `INSERT` \| `UPDATE` \| `ARCHIVE` \| `CONFLICT` |
| `field_name` | `STRING` | Yes | Column name (`NULL` for `INSERT`) |
| `old_value` | `STRING` | Yes | Previous value serialized as string |
| `new_value` | `STRING` | Yes | New value serialized as string (for `INSERT`: title) |
| `changed_by` | `STRING` | No | User who made/attempted the change |
| `changed_at` | `TIMESTAMP` | No | Event time (UTC) |
| `version_after` | `INT` | Yes | Task `version` after the write (`NULL` for unresolved conflict) |

## 3. Caching & Refresh Strategy
- `get_repository()` — `@st.cache_resource` (lives for the Streamlit server process; warms Spark + ensures tables exist).
- `cached_domains()` — `@st.cache_data(ttl=60)` (reloads YAML within 1 minute of edits).
- `cached_domain_summary()` & `cached_board_tasks()` — `@st.cache_data(ttl=15)`, explicitly cleared via `clear_data_cache()` on Refresh and after every write.
- In Phase 3, the board view will be wrapped in `@st.fragment(run_every="30s")` (paused while unsaved edits exist) so users see teammates' changes automatically.

## 4. Configuration (`config/domains.yaml` & Env Vars)
- `domains.yaml` defines `key` (immutable DB identifier), `name`, `icon`, `description`, and `teams` (`key`, `name`).
- Environment variables:
  - `SPARK_MODE`: `local` (default) | `databricks`
  - `TODO_DATA_DIR`: local Delta path (default `./data`)
  - `TODO_CATALOG`: Unity Catalog name (default `workspace`)
  - `TODO_SCHEMA`: schema name (default `todo_app`)
  - `TODO_DONE_VISIBLE_DAYS`: days Done tasks stay on the active board (default `7`)
