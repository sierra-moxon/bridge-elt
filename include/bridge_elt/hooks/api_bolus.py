"""Ingest hook: download a zipped file bolus from a partner API endpoint.

For partners that publish periodic exports as one zip (dumps, releases,
report bundles). Example:

    import dlt
    from bridge_elt.hooks.api_bolus import api_bolus_resource

    rows = api_bolus_resource(
        name="export",
        url="https://partner.example.org/api/v1/bridge-export.zip",
        token_env="NMDC_API_TOKEN",  # optional bearer token, from the env
    )
    pipeline = dlt.pipeline(..., dataset_name="raw_nmdc")
    pipeline.run([rows], loader_file_format="parquet")
"""

import io
import os
import zipfile
from collections.abc import Iterator
from typing import Any

import dlt
import requests

from bridge_elt.hooks.parsing import SUPPORTED_SUFFIXES, iter_rows


def fetch_bolus(url: str, token_env: str | None = None, timeout: int = 300) -> bytes:
    """Download the zip; auth via a bearer token read from the environment."""
    headers = {}
    if token_env:
        headers["Authorization"] = f"Bearer {os.environ[token_env]}"
    response = requests.get(url, headers=headers, timeout=timeout)
    response.raise_for_status()
    return response.content


def iter_bolus_rows(zip_bytes: bytes, member_suffixes=SUPPORTED_SUFFIXES) -> Iterator[dict]:
    """Yield rows from every supported member file inside the zip, tagging
    each row with the member it came from (_source_member)."""
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as archive:
        for member in sorted(archive.namelist()):
            if member.endswith("/") or not member.lower().endswith(member_suffixes):
                continue
            with archive.open(member) as fileobj:
                for row in iter_rows(member, fileobj):
                    yield {**row, "_source_member": member}


def api_bolus_resource(
    name: str,
    url: str,
    token_env: str | None = None,
    columns: dict | None = None,
    write_disposition: str = "replace",
) -> Any:
    """A dlt resource over a zipped bolus downloaded from an API endpoint."""

    @dlt.resource(name=name, write_disposition=write_disposition, columns=columns)
    def bolus_rows() -> Iterator[dict]:
        yield from iter_bolus_rows(fetch_bolus(url, token_env=token_env))

    return bolus_rows
