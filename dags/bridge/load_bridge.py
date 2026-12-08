"""EL: dlt writes measurement Parquet to S3, then the files are registered as
Iceberg tables (LinkML-generated DDL + add_files)."""

from datetime import datetime

from airflow.sdk import dag, task
from common import DEFAULT_ARGS, RAW_BRIDGE_ASSET


@dag(
    dag_id="load_bridge",
    schedule="0 6 * * *",  # daily at 06:00
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    default_args=DEFAULT_ARGS,
    tags=["bridge", "dlt", "extract-load", "lakehouse"],
)
def load_bridge():
    @task
    def run_dlt_load() -> str:
        # Imports stay inside tasks; DAG files are parsed every ~30s.
        from bridge_elt.pipelines import run_bridge_pipeline

        return run_bridge_pipeline()

    @task(outlets=[RAW_BRIDGE_ASSET])
    def register_iceberg_tables() -> list[str]:
        from bridge_elt.lakehouse import register_raw_tables

        return register_raw_tables(dataset="raw_bridge")

    run_dlt_load() >> register_iceberg_tables()


load_bridge()
