# Onboarding: cp .env.example .env, `just up`, `just run`. Only Docker + just
# needed; all Python runs in the pipeline container.

compose_run := "docker compose run --rm --build"

default:
    @just --list

# Start the local lakehouse: Trino (:8081), SeaweedFS S3 (:8333) + file browser (:8889)
up:
    docker compose up -d

# Stop the stack
down:
    docker compose down

# Stop the stack and wipe all volumes (catalog, object store)
nuke:
    docker compose down -v

# Tail logs for every service
logs:
    docker compose logs -f

# Build the pipeline image
build:
    docker compose build pipeline

# Run the full pipeline: dlt load, Iceberg registration, codegen, dbt run + test
run:
    {{compose_run}} pipeline bridge-elt-run

# Run unit tests
test:
    {{compose_run}} --no-deps pipeline pytest -v

# Regenerate dbt sources/contracts/tests from the bridge_central_schema LinkML schema
codegen:
    {{compose_run}} --no-deps pipeline bridge-elt-codegen --dbt-dir dbt

# End-to-end test: start the local lakehouse, run the pipeline, assert row counts
integration:
    ./scripts/integration_test.sh

# Lint and check formatting
lint:
    {{compose_run}} --no-deps pipeline sh -c "ruff check . && ruff format --check ."

# Auto-fix lint issues and reformat
fmt:
    {{compose_run}} --no-deps pipeline sh -c "ruff check --fix . && ruff format ."

# Run dbt models against the lakehouse
dbt-run:
    {{compose_run}} pipeline dbt run --project-dir dbt --profiles-dir dbt

# Run dbt data-quality tests
dbt-test:
    {{compose_run}} pipeline dbt test --project-dir dbt --profiles-dir dbt

# Re-resolve uv.lock after editing pyproject.toml (writes the host file)
lock:
    {{compose_run}} --no-deps pipeline uv lock

# Shell inside the pipeline container
shell:
    {{compose_run}} pipeline bash

# Optional host virtualenv, for IDE autocomplete/debugging (requires uv)
install:
    uv sync
