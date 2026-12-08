"""Tests for the LinkML -> dbt code generation. Plain pytest, no Airflow."""

from pathlib import Path

import pytest
from bridge_elt import schema_codegen as cg

REPO_ROOT = Path(__file__).parent.parent
DBT_DIR = REPO_ROOT / "include" / "dbt"


@pytest.fixture(scope="module")
def sv():
    return cg.load_schemaview()


def induced_slot(sv, class_name, slot_name):
    return next(s for s in sv.class_induced_slots(class_name) if s.name == slot_name)


def test_storage_range_resolves_scalars_enums_and_custom_types(sv):
    measurement = {s.name: s for s in sv.class_induced_slots("Measurement")}
    assert cg.storage_range(sv, measurement["numeric_value"]) == "double"
    assert cg.storage_range(sv, measurement["sample_size"]) == "integer"
    assert cg.storage_range(sv, measurement["measurement_id"]) == "uriorcurie"
    # Enum range stored as its scalar type; semantics return as tests.
    assert cg.storage_range(sv, measurement["statistic"]) == "string"
    # Custom type PartialDateTime resolves through typeof to string.
    assert cg.storage_range(sv, measurement["observed_time"]) == "string"


def test_dlt_columns_cover_all_measurement_slots(sv):
    columns = cg.dlt_columns("Measurement", sv)
    slot_names = {s.name for s in sv.class_induced_slots("Measurement")}
    assert set(columns) == slot_names
    assert columns["numeric_value"] == {"data_type": "double"}
    assert columns["sample_size"] == {"data_type": "bigint"}


def test_dbt_column_tests_from_linkml_constraints(sv):
    statistic = cg.dbt_column(sv, induced_slot(sv, "Measurement", "statistic"))
    accepted = statistic["data_tests"][0]["accepted_values"]["arguments"]["values"]
    assert "mean" in accepted and "median" in accepted

    key = cg.dbt_column(sv, induced_slot(sv, "Attribute", "key"))
    assert "not_null" in key["data_tests"]

    sample_id = cg.dbt_column(sv, induced_slot(sv, "Identified", "id"))
    assert set(sample_id["data_tests"]) >= {"unique", "not_null"}


def test_trino_ddl_from_schema(sv):
    ddl = cg.trino_ddl(sv, "Measurement", "iceberg.raw_bridge.measurement")
    assert ddl.startswith("CREATE OR REPLACE TABLE iceberg.raw_bridge.measurement")
    assert "numeric_value double" in ddl
    assert "sample_size bigint" in ddl
    assert "observed_time varchar" in ddl
    assert "format = 'PARQUET'" in ddl


def test_singular_tests_cover_ranges_patterns_and_conditions(sv):
    tests = cg.singular_tests(sv, "Measurement", "measurement")
    assert "standard_deviation < 0" in tests["range_measurement_standard_deviation"]
    assert "sample_size < 1" in tests["range_measurement_sample_size"]
    # Slot-level and type-level patterns both generate regex tests (Trino SQL).
    assert "regexp_like" in tests["pattern_measurement_observed_property"]
    assert "regexp_like" in tests["pattern_measurement_observed_time"]
    # exactly_one_of: observed_property XOR property_label.
    assert "observed_property" in tests["exactly_one_of_measurement"]
    assert "!= 1" in tests["exactly_one_of_measurement"]
    # any_of: at least one value slot present.
    assert "raw_value is null" in tests["any_of_measurement"]
    assert "missing_value_reason is null" in tests["any_of_measurement"]


def test_demo_rows_satisfy_generated_constraints(sv):
    """The demo measurements must pass the same constraints the generated
    dbt tests enforce, so the stack comes up green."""
    from bridge_elt.sources.bridge_measurements import DEMO_MEASUREMENTS, full_rows

    value_slots = [
        "raw_value",
        "numeric_value",
        "minimum_numeric_value",
        "maximum_numeric_value",
        "coded_value",
        "missing_value_reason",
    ]
    rows = list(full_rows(DEMO_MEASUREMENTS))
    slot_names = {s.name for s in sv.class_induced_slots("Measurement")}
    for row in rows:
        assert set(row) == slot_names
        named = [row["observed_property"], row["property_label"]]
        assert sum(v is not None for v in named) == 1
        assert any(row[s] is not None for s in value_slots)


def test_generated_files_are_up_to_date(tmp_path):
    """Drift check: the committed dbt files must match a fresh generation.
    Regenerate with `just codegen` after changing the schema dependency."""
    written = cg.generate(tmp_path)
    assert written, "generation produced no files"
    for path in written:
        committed = DBT_DIR / path.relative_to(tmp_path)
        assert committed.exists(), f"missing committed file: {committed} (run `just codegen`)"
        assert committed.read_text() == path.read_text(), (
            f"{committed} is out of date (run `just codegen`)"
        )
