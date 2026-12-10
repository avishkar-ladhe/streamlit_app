"""Streamlit helpers shared by all pages (cached Spark/repository, styling)."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from todo.config import Domain, get_settings, load_domains
from todo.repository import TaskRepository
from todo.schema import create_tables
from todo.spark import get_spark

STATUS_ICONS = {"To Do": "⚪ To Do", "In Progress": "🔵 In Progress", "Blocked": "🔴 Blocked", "Done": "🟢 Done"}
PRIORITY_ICONS = {"Low": "▫️ Low", "Medium": "🔸 Medium", "High": "🔶 High", "Critical": "🚨 Critical"}


@st.cache_resource(show_spinner="Starting Spark (first load takes ~15s)…")
def get_repository() -> TaskRepository:
    spark = get_spark()
    create_tables(spark)
    return TaskRepository(spark, get_settings())


@st.cache_data(ttl=60)
def cached_domains() -> list[Domain]:
    return load_domains()


@st.cache_data(ttl=15, show_spinner=False)
def cached_domain_summary() -> dict[str, dict[str, int]]:
    return get_repository().domain_summary()


@st.cache_data(ttl=15, show_spinner="Loading tasks…")
def cached_board_tasks(domain: str, team: str) -> pd.DataFrame:
    return get_repository().list_board_tasks(domain, team)


def clear_data_cache() -> None:
    cached_domain_summary.clear()
    cached_board_tasks.clear()
