"""Starburst/Trino lakehouse access.

dlt writes Parquet to S3; these helpers register those files as Iceberg tables
in the lakehouse (CREATE OR REPLACE TABLE from the LinkML-generated DDL, then
``add_files``, which registers the Parquet without copying or rewriting it).
Trino stays the only engine that touches data after load.

Connection settings come from the environment (see .env.example): TRINO_HOST,
TRINO_PORT, TRINO_USER, TRINO_PASSWORD (empty for unauthenticated local
Trino), TRINO_CATALOG, and DESTINATION__FILESYSTEM__BUCKET_URL (shared with
dlt, so registration always points at the prefix dlt wrote).
"""

import os

import trino

from bridge_elt.schema_codegen import TABLES, load_schemaview, trino_ddl


def _connection() -> trino.dbapi.Connection:
    host = os.environ["TRINO_HOST"]
    port = int(os.environ.get("TRINO_PORT", "8080"))
    user = os.environ.get("TRINO_USER", "bridge-elt")
    catalog = os.environ.get("TRINO_CATALOG", "iceberg")
    password = os.environ.get("TRINO_PASSWORD") or None
    kwargs: dict = {"host": host, "port": port, "user": user, "catalog": catalog}
    if password:
        kwargs["auth"] = trino.auth.BasicAuthentication(user, password)
        kwargs["http_scheme"] = "https"
    return trino.dbapi.connect(**kwargs)


def _execute(cursor, sql: str) -> list:
    cursor.execute(sql)
    return cursor.fetchall()


def table_location(dataset: str, table: str) -> str:
    """Where dlt wrote a table's Parquet files (dlt filesystem layout:
    <bucket_url>/<dataset>/<table>/)."""
    bucket_url = os.environ["DESTINATION__FILESYSTEM__BUCKET_URL"].rstrip("/")
    return f"{bucket_url}/{dataset}/{table}/"


def register_raw_tables(dataset: str, tables: dict[str, str] | None = None) -> list[str]:
    """Create/replace the Iceberg raw tables from the LinkML-generated DDL and
    register dlt's Parquet files into them. Idempotent: rerunning replaces the
    table and re-registers the current files.

    Returns the fully qualified tables registered.
    """
    sv = load_schemaview()
    tables = tables if tables is not None else TABLES
    catalog = os.environ.get("TRINO_CATALOG", "iceberg")
    registered: list[str] = []

    connection = _connection()
    try:
        cursor = connection.cursor()
        schema_location = os.environ.get("LAKEHOUSE_RAW_LOCATION")
        with_location = f" WITH (location = '{schema_location}')" if schema_location else ""
        _execute(cursor, f"CREATE SCHEMA IF NOT EXISTS {catalog}.{dataset}{with_location}")

        for class_name, table in tables.items():
            qualified = f"{catalog}.{dataset}.{table}"
            _execute(cursor, trino_ddl(sv, class_name, qualified))
            _execute(
                cursor,
                f"ALTER TABLE {qualified} EXECUTE add_files("
                f"location => '{table_location(dataset, table)}', format => 'PARQUET')",
            )
            registered.append(qualified)
    finally:
        connection.close()
    return registered
