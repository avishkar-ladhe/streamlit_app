"""Home page: list of domains. Clicking a domain opens its team board."""

import streamlit as st

from todo.ui import cached_domain_summary, cached_domains, get_repository

st.title("✅ Team To-Do")
st.caption("Pick your domain to see your team's to-do list.")

get_repository()  # warm up Spark + ensure tables exist
domains = cached_domains()
summary = cached_domain_summary()

if not domains:
    st.warning("No domains configured. Add some to `config/domains.yaml`.")
    st.stop()

COLS_PER_ROW = 3
for start in range(0, len(domains), COLS_PER_ROW):
    cols = st.columns(COLS_PER_ROW)
    for col, domain in zip(cols, domains[start : start + COLS_PER_ROW]):
        stats = summary.get(domain.key, {"open": 0, "blocked": 0, "done_7d": 0})
        with col.container(border=True):
            st.subheader(f"{domain.icon} {domain.name}")
            st.caption(domain.description or " ")
            st.markdown(
                f"**{len(domain.teams)}** teams · **{stats['open']}** open · "
                f"**{stats['blocked']}** blocked · **{stats['done_7d']}** done (7d)"
            )
            if st.button("Open →", key=f"open_{domain.key}", use_container_width=True, type="primary"):
                st.session_state["domain"] = domain.key
                st.session_state.pop("team", None)
                st.switch_page("views/team_board.py")
