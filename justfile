# Onboarding: cp .env.example .env, edit it, `just up`.

default:
    @just --list

# Start Airflow (:8080) plus the local lakehouse: Trino (:8081), SeaweedFS S3
# (:8333) and its file browser (:8889)
up:
    docker compose --profile local-lakehouse up --build -d

# Start Airflow only, against an external Starburst cluster (set TRINO_* in .env)
up-external:
    docker compose up --build -d

# Stop the stack
down:
    docker compose --profile local-lakehouse down

# Stop the stack and wipe all volumes (postgres, object store)
nuke:
    docker compose --profile local-lakehouse down -v

# Tail logs for every service
logs:
    docker compose logs -f

# Install the package + dev deps locally (uv-managed virtualenv)
install:
    uv sync

# Regenerate dbt sources/contracts/tests from the ber_central_schema LinkML schema
codegen:
    uv run bridge-elt-codegen --dbt-dir include/dbt

# Run unit tests + the DAG integrity test
test:
    uv run pytest -v

# End-to-end test: start the local lakehouse, run both DAGs, assert row counts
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

# Run dbt models against the lakehouse (inside the scheduler container)
dbt-run:
    docker compose exec airflow-scheduler bash -c "cd /opt/airflow/include/dbt && dbt run --profiles-dir ."

# Run dbt data-quality tests
dbt-test:
    docker compose exec airflow-scheduler bash -c "cd /opt/airflow/include/dbt && dbt test --profiles-dir ."

# Open a shell in the scheduler container
shell:
    docker compose exec airflow-scheduler bash
