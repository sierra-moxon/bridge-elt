"""EL: load BRIDGE measurements into the warehouse with dlt.

The dlt resource carries column hints generated from the ber_central_schema
LinkML schema, so the raw_bridge.measurement table dlt creates matches the
schema that also drives the dbt contracts and tests downstream.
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
    tags=["bridge", "dlt", "extract-load"],
)
def load_bridge():
    @task(outlets=[RAW_BRIDGE_ASSET])
    def run_dlt_load() -> str:
        from bridge_elt.pipelines import run_bridge_pipeline

        return run_bridge_pipeline()

    run_dlt_load()


load_bridge()
