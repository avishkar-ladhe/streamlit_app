"""Create the Delta tables and (optionally) load sample tasks.

Usage:
    python -m scripts.init_tables            # create tables only
    python -m scripts.init_tables --seed     # create tables + sample data (skipped if data exists)
"""

from __future__ import annotations

import argparse
import random
from datetime import timedelta

from todo.config import PRIORITIES, get_settings, load_domains
from todo.repository import TaskRepository, utcnow
from todo.schema import create_tables
from todo.spark import get_spark

SAMPLE_TITLES = [
    "Set up CI pipeline",
    "Write onboarding docs",
    "Fix flaky integration test",
    "Review access permissions",
    "Upgrade library versions",
    "Prepare sprint demo",
    "Investigate slow query",
    "Add monitoring alerts",
    "Clean up old backlog items",
    "Draft quarterly roadmap",
    "Migrate config to YAML",
    "Validate data contracts",
]
SAMPLE_PEOPLE = ["Asha", "Ben", "Chen", "Divya", "Elena", "Farhan"]


def sample_tasks(seed: int = 42) -> list[dict]:
    rng = random.Random(seed)
    now = utcnow()
    tasks = []
    for domain in load_domains():
        for team in domain.teams:
            for title in rng.sample(SAMPLE_TITLES, k=6):
                created = now - timedelta(days=rng.randint(3, 40), hours=rng.randint(0, 23))
                status = rng.choice(["To Do", "To Do", "In Progress", "In Progress", "Blocked", "Done", "Done"])
                completed = None
                if status == "Done":
                    # Some recently done (visible on board), some older (history only).
                    completed = min(now, created + timedelta(days=rng.randint(1, 30)))
                tasks.append(
                    {
                        "domain": domain.key,
                        "team": team.key,
                        "title": title,
                        "description": f"{title} for the {team.name} team.",
                        "assignee": rng.choice(SAMPLE_PEOPLE),
                        "status": status,
                        "priority": rng.choice(PRIORITIES),
                        "due_date": (created + timedelta(days=rng.randint(5, 30))).date(),
                        "created_at": created,
                        "updated_at": completed or created,
                        "completed_at": completed,
                    }
                )
    return tasks


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", action="store_true", help="insert sample tasks if the table is empty")
    args = parser.parse_args()

    settings = get_settings()
    spark = get_spark()
    create_tables(spark, settings)
    print(f"Tables ready ({settings.spark_mode} mode):\n  {settings.tasks_table}\n  {settings.log_table}")

    if args.seed:
        repo = TaskRepository(spark, settings)
        if repo.count_tasks() > 0:
            print("Tasks table already has data - skipping seed.")
        else:
            n = repo.insert_tasks(sample_tasks(), user="seed-script")
            print(f"Inserted {n} sample tasks.")


if __name__ == "__main__":
    main()
