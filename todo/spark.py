"""SparkSession factory.

* local      -> local PySpark with Delta Lake (delta-spark), tables stored under TODO_DATA_DIR
* databricks -> Databricks Connect (Phase 5); uses the standard DATABRICKS_HOST /
                DATABRICKS_TOKEN (or a configured profile) for authentication
"""

from __future__ import annotations

import threading

from pyspark.sql import SparkSession

from todo.config import get_settings

_lock = threading.Lock()
_session: SparkSession | None = None


def _build_local() -> SparkSession:
    from delta import configure_spark_with_delta_pip

    settings = get_settings()
    settings.data_dir.mkdir(parents=True, exist_ok=True)
    builder = (
        SparkSession.builder.appName("team-todo")
        .master("local[*]")
        .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
        .config("spark.sql.catalog.spark_catalog", "org.apache.spark.sql.delta.catalog.DeltaCatalog")
        .config("spark.sql.warehouse.dir", str(settings.data_dir / "_warehouse"))
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.sql.shuffle.partitions", "4")  # tiny data; avoid 200 empty tasks
        .config("spark.ui.showConsoleProgress", "false")
        .config("spark.sql.execution.arrow.pyspark.enabled", "true")
        .config("spark.driver.extraJavaOptions", "-Dderby.system.home=" + str(settings.data_dir / "_derby"))
    )
    spark = configure_spark_with_delta_pip(builder).getOrCreate()
    spark.sparkContext.setLogLevel("WARN")
    return spark


def _build_databricks() -> SparkSession:
    try:
        from databricks.connect import DatabricksSession
    except ImportError as exc:  # pragma: no cover - only in databricks mode
        raise RuntimeError(
            "SPARK_MODE=databricks requires the 'databricks-connect' package (Phase 5)."
        ) from exc
    spark = DatabricksSession.builder.serverless().getOrCreate()
    spark.conf.set("spark.sql.session.timeZone", "UTC")
    return spark


def get_spark() -> SparkSession:
    """Return a process-wide SparkSession (thread-safe, created once)."""
    global _session
    if _session is None:
        with _lock:
            if _session is None:
                mode = get_settings().spark_mode
                _session = _build_databricks() if mode == "databricks" else _build_local()
    return _session
