"""Ingest hook: page through a partner's JSON REST API.

For partners that expose records behind a paginated endpoint. Example:

    import dlt
    from bridge_elt.hooks.rest_api import rest_api_resource

    rows = rest_api_resource(
        name="biosamples",
        base_url="https://api.partner.example.org",
        endpoint="biosamples",
    )
    pipeline = dlt.pipeline(..., dataset_name="raw_nmdc")
    pipeline.run([rows], loader_file_format="parquet")
"""

from collections.abc import Iterator
from typing import Any

import dlt
import requests


def fetch_page(
    base_url: str, endpoint: str, page: int, per_page: int = 100, token: str | None = None
) -> list[dict]:
    """Fetch one page of results. Pure HTTP; easy to mock in tests."""
    headers = {"Authorization": f"Bearer {token}"} if token else {}
    response = requests.get(
        f"{base_url}/{endpoint}",
        params={"page": page, "per_page": per_page},
        headers=headers,
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


def paginate(
    base_url: str, endpoint: str, per_page: int = 100, token: str | None = None
) -> Iterator[dict]:
    """Yield records across all pages until the API returns an empty page."""
    page = 1
    while True:
        records = fetch_page(base_url, endpoint, page, per_page, token=token)
        if not records:
            return
        yield from records
        page += 1


def rest_api_resource(
    name: str,
    base_url: str,
    endpoint: str,
    columns: dict | None = None,
    write_disposition: str = "replace",
    per_page: int = 100,
    token: str | None = None,
) -> Any:
    """A dlt resource over a paginated JSON REST API."""

    @dlt.resource(name=name, write_disposition=write_disposition, columns=columns)
    def api_rows() -> Iterator[dict]:
        yield from paginate(base_url, endpoint, per_page=per_page, token=token)

    return api_rows
