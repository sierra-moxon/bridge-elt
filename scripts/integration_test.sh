#!/usr/bin/env bash
# End-to-end test against the local lakehouse: start the stack, run the
# pipeline container, assert row counts in Trino. Run locally with
# `just integration`. Requires only Docker.
set -euo pipefail
cd "$(dirname "$0")/.."

TIMEOUT=${INTEGRATION_TIMEOUT:-600}

[ -f .env ] || cp .env.example .env

docker compose up -d

wait_for() {
    local description=$1 deadline=$((SECONDS + TIMEOUT))
    shift
    until "$@" >/dev/null 2>&1; do
        if ((SECONDS >= deadline)); then
            echo "TIMEOUT waiting for: ${description}" >&2
            docker compose ps >&2
            exit 1
        fi
        sleep 5
    done
    echo "ok: ${description}"
}

service_healthy() {
    [ "$(docker compose ps --format '{{.Health}}' "$1")" = "healthy" ]
}

for service in postgres seaweedfs trino; do
    wait_for "${service} healthy" service_healthy "${service}"
done

docker compose run --rm --build pipeline bridge-elt-run
echo "ok: bridge-elt-run"

trino_count() {
    docker compose exec -T trino trino --output-format TSV --execute "SELECT count(*) FROM $1" | tr -d '[:space:]'
}

assert_count() {
    local table=$1 expected=$2 actual
    actual=$(trino_count "${table}")
    if [ "${actual}" != "${expected}" ]; then
        echo "FAIL: ${table} has ${actual} rows, expected ${expected}" >&2
        exit 1
    fi
    echo "ok: ${table} = ${expected} rows"
}

assert_count "iceberg.raw_bridge.measurement" 3
assert_count "iceberg.analytics_bridge.stg_measurement" 3

echo "integration test passed"
