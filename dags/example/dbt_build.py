"""T: transform raw data in the warehouse with dbt.

Triggered by the RAW_EXAMPLE_ASSET dataset (produced by the load_example DAG)
instead of a cron schedule, and always runs `dbt test` right after `dbt run` —
data-quality failures fail the pipeline loudly.
"""

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import dag
from common import ANALYTICS_ASSET, DBT_PROJECT_DIR, DEFAULT_ARGS, RAW_EXAMPLE_ASSET


@dag(
    dag_id="dbt_build",
    schedule=[RAW_EXAMPLE_ASSET],  # runs whenever the raw load completes
    catchup=False,
    max_active_runs=1,
    default_args=DEFAULT_ARGS,
    tags=["example", "dbt", "transform"],
)
def dbt_build():
    dbt_run = BashOperator(
        task_id="dbt_run",
        bash_command=(
            f"cd {DBT_PROJECT_DIR} && dbt run --profiles-dir . --select source:raw_example+"
        ),
    )

    dbt_test = BashOperator(
        task_id="dbt_test",
        bash_command=(
            f"cd {DBT_PROJECT_DIR} && dbt test --profiles-dir . --select source:raw_example+"
        ),
        outlets=[ANALYTICS_ASSET],
    )

    dbt_run >> dbt_test


dbt_build()
