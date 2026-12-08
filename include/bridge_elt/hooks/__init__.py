"""Ingest hooks: reusable extract patterns, each a dlt resource factory.

- ``s3_ingest`` — files the partner drops into an agreed S3 bucket.
- ``api_bolus`` — a zipped file bolus downloaded from a partner API endpoint.
- ``rest_api`` — a partner REST API, built on dlt's rest_api source.

See docs/partner-onboarding.md.
"""
