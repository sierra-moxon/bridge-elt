# Onboarding: cp .env.example .env, edit it, `just up`.

default:
    @just --list

# Build images and start the full Airflow + warehouse stack (UI at :8080)
up:
    docker compose up --build -d

# Stop the stack
down:
    docker compose down

# Stop the stack and wipe all database volumes
nuke:
    docker compose down -v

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
