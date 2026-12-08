"""Example dlt source: a paginated REST API.

dlt handles schema inference, schema evolution, incremental-load state, and
writing to the destination — this module only has to yield dicts.

Replace this with your real source systems; keep one module per source.
"""

from collections.abc import Iterator
from typing import Any

import dlt
import requests

DEFAULT_BASE_URL = "https://jsonplaceholder.typicode.com"


def fetch_page(base_url: str, resource: str, page: int, per_page: int = 100) -> list[dict]:
    """Fetch one page of results. Pure HTTP; easy to mock in tests."""
    response = requests.get(
        f"{base_url}/{resource}",
        params={"_page": page, "_limit": per_page},
        timeout=30,
    )
    response.raise_for_status()
    return response.json()


def paginate(base_url: str, resource: str, per_page: int = 100) -> Iterator[dict]:
    """Yield records across all pages until the API returns an empty page."""
    page = 1
    while True:
        records = fetch_page(base_url, resource, page, per_page)
        if not records:
            return
        yield from records
        page += 1


@dlt.source
def example_api(base_url: str = DEFAULT_BASE_URL) -> Any:
    """A dlt source with one resource per API endpoint."""

    @dlt.resource(name="posts", write_disposition="replace", primary_key="id")
    def posts() -> Iterator[dict]:
        yield from paginate(base_url, "posts")

    @dlt.resource(name="users", write_disposition="replace", primary_key="id")
    def users() -> Iterator[dict]:
        yield from paginate(base_url, "users")

    return posts, users
