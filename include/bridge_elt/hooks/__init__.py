"""Ingest hooks: reusable extract patterns for partner pipelines.

Each module is one way a partner's data can reach us, wrapped as a dlt
resource factory so a partner EL pipeline is a few lines of wiring:

- ``s3_ingest`` — the partner drops files into an agreed S3 ingest bucket,
  we pick them up.
- ``api_bolus`` — we download a zipped file bolus from a partner API endpoint
  and iterate the rows inside it.
- ``rest_api`` — we page through a partner's JSON REST API.

Whatever the hook, the destination is the same: raw rows land in
``raw_<partner>``, and the partner-owned transform step maps them onto the
BRIDGE central schema (see docs/partner-onboarding.md).
"""
