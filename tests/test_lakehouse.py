"""Unit tests for Iceberg registration — mocked Trino, no network."""

from unittest.mock import MagicMock, patch

import pytest

from bridge_elt import lakehouse


@pytest.fixture
def env(monkeypatch):
    monkeypatch.setenv("TRINO_HOST", "trino")
    monkeypatch.setenv("TRINO_CATALOG", "iceberg")
    monkeypatch.setenv("DESTINATION__FILESYSTEM__BUCKET_URL", "s3://bridge-elt/raw/")
    monkeypatch.delenv("LAKEHOUSE_RAW_LOCATION", raising=False)
    monkeypatch.delenv("TRINO_PASSWORD", raising=False)


def test_table_location_strips_trailing_slash(env):
    assert (
        lakehouse.table_location("raw_bridge", "measurement")
        == "s3://bridge-elt/raw/raw_bridge/measurement/"
    )


def test_register_raw_tables_sql_sequence(env):
    cursor = MagicMock()
    connection = MagicMock()
    connection.cursor.return_value = cursor

    with patch.object(lakehouse.trino.dbapi, "connect", return_value=connection):
        registered = lakehouse.register_raw_tables("raw_bridge")

    assert registered == ["iceberg.raw_bridge.measurement"]
    statements = [call.args[0] for call in cursor.execute.call_args_list]
    assert statements[0] == "CREATE SCHEMA IF NOT EXISTS iceberg.raw_bridge"
    assert statements[1].startswith("CREATE OR REPLACE TABLE iceberg.raw_bridge.measurement")
    assert "EXECUTE add_files(" in statements[2]
    assert "location => 's3://bridge-elt/raw/raw_bridge/measurement/'" in statements[2]
    connection.close.assert_called_once()


def test_register_raw_tables_schema_location(env, monkeypatch):
    monkeypatch.setenv("LAKEHOUSE_RAW_LOCATION", "s3://bridge-elt/lakehouse/raw")
    cursor = MagicMock()
    connection = MagicMock()
    connection.cursor.return_value = cursor

    with patch.object(lakehouse.trino.dbapi, "connect", return_value=connection):
        lakehouse.register_raw_tables("raw_bridge")

    first = cursor.execute.call_args_list[0].args[0]
    assert first == (
        "CREATE SCHEMA IF NOT EXISTS iceberg.raw_bridge"
        " WITH (location = 's3://bridge-elt/lakehouse/raw')"
    )


def test_connection_uses_basic_auth_when_password_set(env, monkeypatch):
    monkeypatch.setenv("TRINO_PASSWORD", "hunter2")
    monkeypatch.setenv("TRINO_USER", "svc-bridge")

    with patch.object(lakehouse.trino.dbapi, "connect") as connect:
        lakehouse._connection()

    kwargs = connect.call_args.kwargs
    assert kwargs["http_scheme"] == "https"
    assert kwargs["user"] == "svc-bridge"
    assert kwargs["auth"] is not None
