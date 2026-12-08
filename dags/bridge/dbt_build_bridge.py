"""T: build the BRIDGE destination tables, schema-first.

Triggered by the raw_bridge dataset. The first task regenerates the dbt
sources, contracts and tests from the ber_central_schema LinkML schema, so the
transform step can never drift from the schema; then dbt runs and tests only
the models downstream of the raw_bridge source.
"""

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import dag
from common import ANALYTICS_ASSET, DBT_PROJECT_DIR, DEFAULT_ARGS, RAW_BRIDGE_ASSET


@dag(
    dag_id="dbt_build_bridge",
    schedule=[RAW_BRIDGE_ASSET],
    catchup=False,
    max_active_runs=1,
    default_args=DEFAULT_ARGS,
    tags=["bridge", "dbt", "transform", "linkml"],
)
def dbt_build_bridge():
    codegen = BashOperator(
        task_id="generate_from_linkml",
        bash_command=f"bridge-elt-codegen --dbt-dir {DBT_PROJECT_DIR}",
    )

    dbt_run = BashOperator(
        task_id="dbt_run",
        bash_command=(
            f"cd {DBT_PROJECT_DIR} && dbt run --profiles-dir . --select source:raw_bridge+"
        ),
    )

    dbt_test = BashOperator(
        task_id="dbt_test",
        bash_command=(
            f"cd {DBT_PROJECT_DIR} && dbt test --profiles-dir . --select source:raw_bridge+"
        ),
        outlets=[ANALYTICS_ASSET],
    )

    codegen >> dbt_run >> dbt_test


dbt_build_bridge()
