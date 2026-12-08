"""Unit tests for the ingest hooks — plain pytest, no Airflow, no network."""

import io
import zipfile
from unittest.mock import patch

import fsspec
import pytest
from bridge_elt.hooks import api_bolus, parsing, rest_api, s3_ingest

# --- parsing ---------------------------------------------------------------


def test_iter_rows_jsonl():
    data = io.BytesIO(b'{"id": 1}\n\n{"id": 2}\n')
    assert [r["id"] for r in parsing.iter_rows("a.jsonl", data)] == [1, 2]


def test_iter_rows_csv_and_tsv():
    csv_rows = list(parsing.iter_rows("a.csv", io.BytesIO(b"id,name\n1,ada\n")))
    assert csv_rows == [{"id": "1", "name": "ada"}]
    tsv_rows = list(parsing.iter_rows("a.tsv", io.BytesIO(b"id\tname\n1\tada\n")))
    assert tsv_rows == [{"id": "1", "name": "ada"}]


def test_iter_rows_rejects_unknown_format():
    with pytest.raises(ValueError, match="unsupported format"):
        list(parsing.iter_rows("a.parquet", io.BytesIO(b"")))


# --- s3 ingest bucket --------------------------------------------------------


def test_s3_ingest_reads_bucket_drop():
    fs = fsspec.filesystem("memory")
    fs.pipe("ingest/samples/part-1.jsonl", b'{"id": "s1"}\n')
    fs.pipe("ingest/samples/part-2.jsonl", b'{"id": "s2"}\n')
    fs.pipe("ingest/samples/readme.txt", b"not data")

    rows = list(s3_ingest.iter_bucket_rows("memory://ingest/samples/*.jsonl", fs=fs))
    assert [r["id"] for r in rows] == ["s1", "s2"]
    assert all(r["_source_file"].endswith(".jsonl") for r in rows)


# --- zipped API bolus --------------------------------------------------------


def make_zip(members: dict[str, bytes]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, data in members.items():
            archive.writestr(name, data)
    return buffer.getvalue()


def test_api_bolus_iterates_zip_members():
    bolus = make_zip(
        {
            "export/measurements.csv": b"id,value\nm1,6.8\n",
            "export/studies.jsonl": b'{"id": "st1"}\n',
            "export/notes.txt": b"ignored",
        }
    )
    rows = list(api_bolus.iter_bolus_rows(bolus))
    assert {r.get("id") for r in rows} == {"m1", "st1"}
    assert all("_source_member" in r for r in rows)


def test_fetch_bolus_sends_bearer_token(monkeypatch):
    monkeypatch.setenv("PARTNER_TOKEN", "sekrit")
    captured = {}

    class FakeResponse:
        content = b"zipbytes"

        def raise_for_status(self):
            pass

    def fake_get(url, headers=None, timeout=None):
        captured["headers"] = headers
        return FakeResponse()

    with patch.object(api_bolus.requests, "get", side_effect=fake_get):
        data = api_bolus.fetch_bolus("https://x.example/export.zip", token_env="PARTNER_TOKEN")
    assert data == b"zipbytes"
    assert captured["headers"]["Authorization"] == "Bearer sekrit"


# --- paginated REST API ------------------------------------------------------


def test_rest_api_paginate_stops_on_empty_page():
    pages = {1: [{"id": 1}, {"id": 2}], 2: [{"id": 3}], 3: []}

    def fake_fetch(base_url, endpoint, page, per_page=100, token=None):
        return pages[page]

    with patch.object(rest_api, "fetch_page", side_effect=fake_fetch):
        records = list(rest_api.paginate("http://test", "things"))
    assert [r["id"] for r in records] == [1, 2, 3]
