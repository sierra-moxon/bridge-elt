"""DAG files must import cleanly and form valid DAGs."""

import os
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).parent.parent

# Mirror the container's import paths: dags/ for `common`, include/ for bridge_elt.
sys.path.insert(0, str(REPO_ROOT / "dags"))
sys.path.insert(0, str(REPO_ROOT / "include"))

airflow = pytest.importorskip("airflow", reason="Airflow not installed (dev dependency)")


def test_no_import_errors():
    os.environ.setdefault("AIRFLOW__CORE__LOAD_EXAMPLES", "false")
    from airflow.models import DagBag

    bag = DagBag(dag_folder=str(REPO_ROOT / "dags"), include_examples=False)
    assert bag.import_errors == {}, f"DAG import errors: {bag.import_errors}"
    assert len(bag.dags) >= 2, "Expected at least the two example DAGs to load"


def test_dags_have_required_settings():
    """Every DAG sets catchup=False and max_active_runs=1."""
    from airflow.models import DagBag

    bag = DagBag(dag_folder=str(REPO_ROOT / "dags"), include_examples=False)
    for dag_id, dag in bag.dags.items():
        assert dag.catchup is False, f"{dag_id} must set catchup=False"
        assert dag.max_active_runs == 1, f"{dag_id} must set max_active_runs=1"
