"""Ingest hook: a partner REST API, built on dlt's rest_api source.

dlt's rest_api handles pagination (auto-detected, or declared), auth, and
incremental cursors; this module adds a config builder for the common
one-endpoint case. Pass ``paginator``/``params`` through for anything the
defaults don't cover, or call ``dlt.sources.rest_api.rest_api_source`` with a
full config directly.

Example:

    import dlt
    from bridge_elt.hooks.rest_api import partner_rest_api

    source = partner_rest_api(
        name="biosamples",
        base_url="https://api.partner.example.org",
        endpoint="biosamples",
        token_env="NMDC_API_TOKEN",
    )
    pipeline = dlt.pipeline(..., dataset_name="raw_nmdc")
    pipeline.run(source, loader_file_format="parquet")
"""

import os
from typing import Any

from dlt.sources.rest_api import rest_api_source


def build_config(
    name: str,
    base_url: str,
    endpoint: str,
    params: dict | None = None,
    paginator: dict | None = None,
    token_env: str | None = None,
    columns: dict | None = None,
    write_disposition: str = "replace",
) -> dict:
    """rest_api_source config for one endpoint.

    paginator: a dlt paginator config, e.g. {"type": "page_number",
    "base_page": 1, "total_path": None}; omitted, dlt auto-detects.
    token_env: environment variable holding a bearer token.
    """
    client: dict = {"base_url": base_url}
    if token_env:
        client["auth"] = {"type": "bearer", "token": os.environ[token_env]}
    if paginator:
        client["paginator"] = paginator
    resource: dict = {
        "name": name,
        "endpoint": {"path": endpoint, "params": params or {}},
        "write_disposition": write_disposition,
    }
    if columns:
        resource["columns"] = columns
    return {"client": client, "resources": [resource]}


def partner_rest_api(*args: Any, **kwargs: Any) -> Any:
    """A dlt source over one paginated REST endpoint; see build_config."""
    return rest_api_source(build_config(*args, **kwargs))
