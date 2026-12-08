"""EL: load BRIDGE measurements into the Starburst lakehouse with dlt.

Two steps: dlt writes Parquet to S3 with column hints generated from the
ber_central_schema LinkML schema, then the files are registered as Iceberg
tables (CREATE OR REPLACE TABLE from LinkML-generated DDL + add_files). The
same schema drives the dbt contracts and tests downstream.
"""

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
        from bridge_elt.pipelines import run_bridge_pipeline

        return run_bridge_pipeline()

    @task(outlets=[RAW_BRIDGE_ASSET])
    def register_iceberg_tables() -> list[str]:
        from bridge_elt.lakehouse import register_raw_tables

        return register_raw_tables(dataset="raw_bridge")

    run_dlt_load() >> register_iceberg_tables()


load_bridge()
