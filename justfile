# Onboarding: cp .env.example .env, edit it, `just up`, `just run`.

set dotenv-load := true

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

# Install the package + dev deps (uv-managed virtualenv)
install:
    uv sync

# Run the full pipeline: dlt load, Iceberg registration, codegen, dbt run + test
run:
    uv run bridge-elt-run

# Regenerate dbt sources/contracts/tests from the ber_central_schema LinkML schema
codegen:
    uv run bridge-elt-codegen --dbt-dir dbt

# Run unit tests
test:
    uv run pytest -v

# End-to-end test: start the local lakehouse, run the pipeline, assert row counts
integration:
    ./scripts/integration_test.sh

# Lint and check formatting
lint:
    uv run ruff check .
    uv run ruff format --check .

# Auto-fix lint issues and reformat
fmt:
    uv run ruff check --fix .
    uv run ruff format .

# Run dbt models against the lakehouse
dbt-run:
    uv run dbt run --project-dir dbt --profiles-dir dbt

# Run dbt data-quality tests
dbt-test:
    uv run dbt test --project-dir dbt --profiles-dir dbt
