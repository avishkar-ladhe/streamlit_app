"""Team board: team drop-down at the top, then that team's to-do list.

Phase 1 is read-only; editing arrives in Phase 2.
"""

import streamlit as st

from todo.config import get_domain, get_settings
from todo.ui import (
    PRIORITY_ICONS,
    STATUS_ICONS,
    cached_board_tasks,
    cached_domains,
    clear_data_cache,
    get_repository,
)

domains = cached_domains()

# Domain comes from the home page (session) or the URL (?domain=...), so links are shareable.
domain_key = st.session_state.get("domain") or st.query_params.get("domain")
domain = get_domain(domain_key, domains)

if domain is None:
    st.info("Choose a domain first.")
    if st.button("← Back to domains"):
        st.switch_page("views/home.py")
    st.stop()

st.session_state["domain"] = domain.key

top_left, top_right = st.columns([3, 1], vertical_alignment="bottom")
with top_left:
    st.title(f"{domain.icon} {domain.name}")
with top_right:
    if st.button("← All domains", use_container_width=True):
        st.switch_page("views/home.py")

if not domain.teams:
    st.warning("This domain has no teams configured in `config/domains.yaml`.")
    st.stop()

team_keys = [t.key for t in domain.teams]
requested_team = st.session_state.get("team") or st.query_params.get("team")
default_index = team_keys.index(requested_team) if requested_team in team_keys else None

sel_col, refresh_col = st.columns([3, 1], vertical_alignment="bottom")
with sel_col:
    team_key = st.selectbox(
        "Your team",
        options=team_keys,
        index=default_index,
        format_func=lambda k: domain.team(k).name,
        placeholder="Select your team…",
    )
with refresh_col:
    if st.button("🔄 Refresh", use_container_width=True):
        clear_data_cache()

st.query_params.update({"domain": domain.key, **({"team": team_key} if team_key else {})})
if not team_key:
    st.info("Select your team to see its to-do list.")
    st.stop()
st.session_state["team"] = team_key

get_repository()
tasks = cached_board_tasks(domain.key, team_key)

# ---- summary metrics
counts = tasks["status"].value_counts() if not tasks.empty else {}
m1, m2, m3, m4 = st.columns(4)
m1.metric("To Do", int(counts.get("To Do", 0)))
m2.metric("In Progress", int(counts.get("In Progress", 0)))
m3.metric("Blocked", int(counts.get("Blocked", 0)))
m4.metric(f"Done (last {get_settings().done_visible_days}d)", int(counts.get("Done", 0)))

# ---- task list (read-only in Phase 1)
if tasks.empty:
    st.info("No tasks yet for this team.")
    st.stop()

view = tasks.copy()
view["status"] = view["status"].map(STATUS_ICONS).fillna(view["status"])
view["priority"] = view["priority"].map(PRIORITY_ICONS).fillna(view["priority"])

st.dataframe(
    view,
    hide_index=True,
    use_container_width=True,
    column_order=["title", "description", "assignee", "status", "priority", "due_date", "updated_by", "updated_at"],
    column_config={
        "title": st.column_config.TextColumn("Task", width="medium"),
        "description": st.column_config.TextColumn("Description", width="large"),
        "assignee": st.column_config.TextColumn("Assignee"),
        "status": st.column_config.TextColumn("Status"),
        "priority": st.column_config.TextColumn("Priority"),
        "due_date": st.column_config.DateColumn("Due", format="YYYY-MM-DD"),
        "updated_by": st.column_config.TextColumn("Last updated by"),
        "updated_at": st.column_config.DatetimeColumn("Updated (UTC)", format="YYYY-MM-DD HH:mm"),
    },
)
st.caption("Read-only view (Phase 1). Editing and adding tasks come in Phase 2.")
