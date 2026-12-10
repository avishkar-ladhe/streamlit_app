"""Entry point: `streamlit run app.py`."""

import streamlit as st

st.set_page_config(page_title="Team To-Do", page_icon="✅", layout="wide")

home = st.Page("views/home.py", title="Domains", icon="🏠", default=True)
board = st.Page("views/team_board.py", title="Team Board", icon="📋", url_path="board")

st.navigation([home, board]).run()
