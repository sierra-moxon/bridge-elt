"""Unit tests for extract logic — plain pytest, no Airflow required."""

from unittest.mock import patch

from bridge_elt.sources import example_api


def test_paginate_stops_on_empty_page():
    pages = {1: [{"id": 1}, {"id": 2}], 2: [{"id": 3}], 3: []}

    def fake_fetch(base_url, resource, page, per_page=100):
        return pages[page]

    with patch.object(example_api, "fetch_page", side_effect=fake_fetch):
        records = list(example_api.paginate("http://test", "posts"))

    assert [r["id"] for r in records] == [1, 2, 3]


def test_paginate_handles_empty_source():
    with patch.object(example_api, "fetch_page", return_value=[]):
        assert list(example_api.paginate("http://test", "posts")) == []
