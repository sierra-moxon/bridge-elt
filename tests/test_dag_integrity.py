"""The one test every Airflow repo should have: catches import errors and
cycles in DAG files before they ever hit the scheduler."""

import os
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).parent.parent

# DAG files import from `common` (sibling module in dags/) and from the
# bridge_elt package in include/ — mirror the container's import paths.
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
    """Every DAG must opt out of backfills and overlapping runs unless it was
    deliberately designed for them (see best-practices checklist)."""
    from airflow.models import DagBag

    bag = DagBag(dag_folder=str(REPO_ROOT / "dags"), include_examples=False)
    for dag_id, dag in bag.dags.items():
        assert dag.catchup is False, f"{dag_id} must set catchup=False"
        assert dag.max_active_runs == 1, f"{dag_id} must set max_active_runs=1"
