"""dlt pipeline runners.

dlt writes Parquet to S3 (filesystem destination; configured via
DESTINATION__FILESYSTEM__* env vars). bridge_elt.lakehouse registers the
files as Iceberg tables in a separate step.
"""

import dlt

from bridge_elt.sources.bridge_measurements import bridge_measurements


def run_bridge_pipeline() -> str:
    """Write measurement Parquet to <bucket_url>/raw_bridge/; returns a load
    summary string."""
    pipeline = dlt.pipeline(
        pipeline_name="bridge_measurements",
        destination="filesystem",
        dataset_name="raw_bridge",
    )
    load_info = pipeline.run(bridge_measurements(), loader_file_format="parquet")
    return str(load_info)
