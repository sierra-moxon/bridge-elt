"""Cross-cutting defaults shared by every DAG.

Alerting and retry policy change here, in one place — DAG files import from
this module instead of redefining their own.
"""

import os
from datetime import timedelta

from airflow.sdk import Asset

# Datasets/Assets used for DAG-to-DAG triggering: the producer DAG declares
# one as an outlet on its final task; consumers use it as their schedule.
RAW_EXAMPLE_ASSET = Asset("warehouse://raw/example")
RAW_BRIDGE_ASSET = Asset("warehouse://raw/bridge")
ANALYTICS_ASSET = Asset("warehouse://analytics")

DBT_PROJECT_DIR = "/opt/airflow/include/dbt"


def get_email_alert_list() -> list[str]:
    """Alert recipients, configured via the ALERT_EMAILS env var."""
    raw = os.environ.get("ALERT_EMAILS", "")
    return [addr.strip() for addr in raw.split(",") if addr.strip()]


DEFAULT_ARGS = {
    "owner": "data-eng",
    "retries": 3,
    "retry_delay": timedelta(minutes=5),
    "retry_exponential_backoff": True,
    "email": get_email_alert_list(),
    "email_on_failure": True,
}
