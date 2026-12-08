"""Helpers for running dlt pipelines.

Credentials come from the environment (DESTINATION__POSTGRES__CREDENTIALS),
never from code — see .env.example.
"""

import dlt

from bridge_elt.sources.bridge_measurements import bridge_measurements
from bridge_elt.sources.example_api import example_api


def run_example_pipeline() -> str:
    """Load the example API into the warehouse's raw_example schema.

    Returns a human-readable load summary (small metadata — fine for XCom).
    """
    pipeline = dlt.pipeline(
        pipeline_name="example_api",
        destination="postgres",
        dataset_name="raw_example",
    )
    load_info = pipeline.run(example_api())
    return str(load_info)


def run_bridge_pipeline() -> str:
    """Load BRIDGE measurements into raw_bridge, with column types hinted from
    the ber_central_schema LinkML schema."""
    pipeline = dlt.pipeline(
        pipeline_name="bridge_measurements",
        destination="postgres",
        dataset_name="raw_bridge",
    )
    load_info = pipeline.run(bridge_measurements())
    return str(load_info)
