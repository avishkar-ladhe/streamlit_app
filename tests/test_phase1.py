"""Phase 1 tests: config loading, table creation, seeding and board reads.

Run with: pytest -q   (first run starts Spark, ~20-30s)
"""

from __future__ import annotations

from datetime import timedelta

import pytest

from todo.config import Settings, load_domains
from todo.repository import TaskRepository, utcnow
from todo.schema import create_tables


@pytest.fixture(scope="session")
def repo(tmp_path_factory):
    import todo.config as cfg

    data_dir = tmp_path_factory.mktemp("delta")
    settings = Settings("local", data_dir, "workspace", "todo_app", 7)
    cfg.get_settings.cache_clear()
    from todo.spark import get_spark

    spark = get_spark()
    create_tables(spark, settings)
    return TaskRepository(spark, settings)


def test_domains_yaml_is_valid():
    domains = load_domains()
    assert domains, "at least one domain expected"
    for d in domains:
        assert d.teams, f"domain {d.key} has no teams"
        assert len({t.key for t in d.teams}) == len(d.teams)


def test_local_table_identifier_is_path_based(tmp_path):
    s = Settings("local", tmp_path, "c", "s", 7)
    assert s.tasks_table.startswith("delta.`") and s.tasks_table.endswith("todo_tasks`")
    s2 = Settings("databricks", tmp_path, "workspace", "todo_app", 7)
    assert s2.tasks_table == "`workspace`.`todo_app`.`todo_tasks`"


def test_board_filters_archived_and_old_done(repo):
    now = utcnow()
    base = {"domain": "d1", "team": "t1", "priority": "High"}
    repo.insert_tasks(
        [
            {**base, "title": "open", "status": "To Do"},
            {**base, "title": "recent done", "status": "Done", "completed_at": now - timedelta(days=2)},
            {**base, "title": "old done", "status": "Done", "completed_at": now - timedelta(days=30)},
            {**base, "title": "archived", "status": "To Do", "is_archived": True},
            {**base, "team": "other", "title": "other team", "status": "To Do"},
        ],
        user="tester",
    )
    titles = set(repo.list_board_tasks("d1", "t1")["title"])
    assert titles == {"open", "recent done"}

    # Historical rows are still in the table and every insert was logged.
    assert repo.count_tasks() == 5
    logs = repo.spark.sql(f"SELECT action, changed_by FROM {repo.settings.log_table}").collect()
    assert len(logs) == 5 and {r["action"] for r in logs} == {"INSERT"}

    summary = repo.domain_summary()["d1"]
    assert summary == {"open": 2, "blocked": 0, "done_7d": 1}


def test_user_input_is_parameterised(repo):
    # A quote in the filter must not break / inject into the query.
    assert repo.list_board_tasks("d1' OR '1'='1", "t1").empty
