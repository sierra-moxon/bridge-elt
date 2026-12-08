"""EL: load the example API into the warehouse with dlt.

Thin wiring only — the actual extract/load logic lives in
include/bridge_elt/pipelines.py, where it can be unit-tested without Airflow.

The final task declares RAW_EXAMPLE_ASSET as an outlet, so the dbt_build DAG
runs whenever this load completes (Airflow Datasets/Assets — no Kafka needed).
"""

from datetime import datetime

from airflow.sdk import dag, task
from common import DEFAULT_ARGS, RAW_EXAMPLE_ASSET


@dag(
    dag_id="load_example",
    schedule="0 6 * * *",  # daily at 06:00
    start_date=datetime(2026, 1, 1),
    catchup=False,
    max_active_runs=1,
    default_args=DEFAULT_ARGS,
    tags=["example", "dlt", "extract-load"],
)
def load_example():
    @task(outlets=[RAW_EXAMPLE_ASSET])
    def run_dlt_load() -> str:
        # Import inside the task: DAG files are parsed every ~30s, so no
        # heavy imports or side effects at module top level.
        from bridge_elt.pipelines import run_example_pipeline

        return run_example_pipeline()

    run_dlt_load()


load_example()
