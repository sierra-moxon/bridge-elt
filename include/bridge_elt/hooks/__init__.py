"""Ingest hooks: reusable extract patterns, each a dlt resource factory.

- ``s3_ingest`` — files the partner drops into an agreed S3 bucket.
- ``api_bolus`` — a zipped file bolus downloaded from a partner API endpoint.
- ``rest_api`` — a paginated JSON REST API.

See docs/partner-onboarding.md.
"""
