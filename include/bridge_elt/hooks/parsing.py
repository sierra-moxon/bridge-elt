"""Row parsing shared by the ingest hooks: one file-like object in, dicts out.
Format is chosen by file extension: .jsonl/.ndjson, .json (array of objects),
.csv, .tsv, .parquet."""

import csv
import io
import json
from collections.abc import Iterator
from typing import BinaryIO

SUPPORTED_SUFFIXES = (".jsonl", ".ndjson", ".json", ".csv", ".tsv", ".parquet")


def iter_rows(filename: str, fileobj: BinaryIO) -> Iterator[dict]:
    """Yield one dict per record from a binary file-like object."""
    name = filename.lower()
    if name.endswith(".parquet"):
        import pyarrow.parquet as pq

        # Buffer: zip members and some remote streams are not seekable.
        table = pq.read_table(io.BytesIO(fileobj.read()))
        yield from table.to_pylist()
        return
    text = io.TextIOWrapper(fileobj, encoding="utf-8")
    if name.endswith((".jsonl", ".ndjson")):
        for line in text:
            if line.strip():
                yield json.loads(line)
    elif name.endswith(".json"):
        records = json.load(text)
        if not isinstance(records, list):
            raise ValueError(f"{filename}: expected a JSON array of objects")
        yield from records
    elif name.endswith((".csv", ".tsv")):
        delimiter = "\t" if name.endswith(".tsv") else ","
        yield from csv.DictReader(text, delimiter=delimiter)
    else:
        raise ValueError(f"{filename}: unsupported format (expected {SUPPORTED_SUFFIXES})")
