"""BRIDGE measurements source. Column hints come from the LinkML schema
(schema_codegen.dlt_columns). DEMO_MEASUREMENTS stands in for an extractor
against a source system."""

from collections.abc import Iterator
from typing import Any

import dlt

from bridge_elt.schema_codegen import dlt_columns, load_schemaview

DEMO_MEASUREMENTS: list[dict] = [
    {
        "measurement_id": "example:meas-001",
        "observed_property": "bridge_property:soil_ph",
        "feature_of_interest": "example:sample-1",
        "raw_value": "6.8",
        "numeric_value": 6.8,
        "value_role": "measured",
        "source_system": "demo",
        "source_record_id": "rec-1",
        "source_field": "ph",
    },
    {
        "measurement_id": "example:meas-002",
        "property_label": "soil temperature",
        "feature_of_interest": "example:sample-1",
        "raw_value": "12.5 +/- 0.4 C (n=3)",
        "numeric_value": 12.5,
        "unit": "Cel",
        "statistic": "mean",
        "standard_deviation": 0.4,
        "sample_size": 3,
        "value_role": "measured",
        "observed_time": "2026-06-15",
        "source_system": "demo",
        "source_record_id": "rec-2",
        "source_field": "temp",
    },
    {
        "measurement_id": "example:meas-003",
        "observed_property": "bridge_property:growth_temperature",
        "feature_of_interest": "example:organism-7",
        "raw_value": "not determined",
        "missing_value_reason": "not_determined",
        "source_system": "demo",
        "source_record_id": "rec-3",
        "source_field": "growth_temp",
    },
]


def full_rows(rows: list[dict], class_name: str = "Measurement") -> Iterator[dict]:
    """Yield rows padded with None for every slot of the class."""
    sv = load_schemaview()
    slots = [slot.name for slot in sv.class_induced_slots(class_name)]
    for row in rows:
        yield {name: row.get(name) for name in slots}


@dlt.source
def bridge_measurements() -> Any:
    @dlt.resource(
        name="measurement",
        write_disposition="replace",
        columns=dlt_columns("Measurement"),
    )
    def measurement() -> Iterator[dict]:
        yield from full_rows(DEMO_MEASUREMENTS)

    return (measurement,)
