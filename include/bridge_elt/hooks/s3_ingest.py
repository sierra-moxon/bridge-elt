"""Ingest hook: an agreed S3 ingest bucket the partner drops files into.

The contract with the partner is the bucket/prefix and the file format —
an agreed, named delivery, not access into their systems. Example:

    import dlt
    from bridge_elt.hooks.s3_ingest import s3_ingest_resource

    rows = s3_ingest_resource(
        name="samples",
        glob_url="s3://emsl-ingest/bridge/samples/*.jsonl",
    )
    pipeline = dlt.pipeline(..., dataset_name="raw_emsl")
    pipeline.run([rows], loader_file_format="parquet")

Credentials come from the environment (AWS_* / fsspec storage options),
never from code.
"""

from collections.abc import Iterator
from typing import Any

import dlt
import fsspec

from bridge_elt.hooks.parsing import iter_rows


def iter_bucket_rows(
    glob_url: str,
    fs: Any | None = None,
    storage_options: dict | None = None,
) -> Iterator[dict]:
    """Yield rows from every file matching a URL glob, tagging each row with
    the file it came from (_source_file) for lineage and debugging."""
    if fs is None:
        fs, path = fsspec.core.url_to_fs(glob_url, **(storage_options or {}))
    else:
        path = fsspec.core.strip_protocol(glob_url)
    matches = sorted(fs.glob(path))
    for match in matches:
        with fs.open(match, "rb") as fileobj:
            for row in iter_rows(match, fileobj):
                yield {**row, "_source_file": match}


def s3_ingest_resource(
    name: str,
    glob_url: str,
    columns: dict | None = None,
    write_disposition: str = "replace",
    storage_options: dict | None = None,
) -> Any:
    """A dlt resource over an S3 ingest bucket drop."""

    @dlt.resource(name=name, write_disposition=write_disposition, columns=columns)
    def bucket_rows() -> Iterator[dict]:
        yield from iter_bucket_rows(glob_url, storage_options=storage_options)

    return bucket_rows
