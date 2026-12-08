"""Helpers for running dlt pipelines against the Starburst lakehouse.

dlt extracts and writes Parquet to S3 (filesystem destination; bucket and
credentials come from DESTINATION__FILESYSTEM__* env vars, never from code —
see .env.example). Registration of those files as Iceberg tables happens in
bridge_elt.lakehouse, as a separate step the DAG wires after the load.
"""

import dlt

from bridge_elt.sources.bridge_measurements import bridge_measurements


def run_bridge_pipeline() -> str:
    """Write BRIDGE measurements as Parquet to s3://<bucket_url>/raw_bridge/,
    with column types hinted from the ber_central_schema LinkML schema.

    Returns a human-readable load summary (small metadata — fine for XCom).
    """
    pipeline = dlt.pipeline(
        pipeline_name="bridge_measurements",
        destination="filesystem",
        dataset_name="raw_bridge",
    )
    load_info = pipeline.run(bridge_measurements(), loader_file_format="parquet")
    return str(load_info)
