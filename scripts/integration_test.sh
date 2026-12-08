#!/usr/bin/env bash
# End-to-end test against the local lakehouse: start the stack, run the
# load_bridge DAG, wait for the asset-triggered dbt_build_bridge DAG, assert
# row counts in Trino. Run locally with `just integration`.
set -euo pipefail
cd "$(dirname "$0")/.."

DC="docker compose --profile local-lakehouse"
TIMEOUT=${INTEGRATION_TIMEOUT:-900}

[ -f .env ] || cp .env.example .env

$DC up -d --build

wait_for() {
    local description=$1 deadline=$((SECONDS + TIMEOUT))
    shift
    until "$@" >/dev/null 2>&1; do
        if ((SECONDS >= deadline)); then
            echo "TIMEOUT waiting for: ${description}" >&2
            $DC ps >&2
            exit 1
        fi
        sleep 10
    done
    echo "ok: ${description}"
}

service_healthy() {
    [ "$($DC ps --format '{{.Health}}' "$1")" = "healthy" ]
}

for service in seaweedfs trino airflow-scheduler airflow-apiserver; do
    wait_for "${service} healthy" service_healthy "${service}"
done

airflow() {
    $DC exec -T airflow-scheduler airflow "$@"
}

dag_succeeded() {
    airflow dags list-runs "$1" --output plain 2>/dev/null | grep -q success
}

dag_registered() {
    airflow dags details "$1"
}

wait_for "load_bridge parsed" dag_registered load_bridge
wait_for "dbt_build_bridge parsed" dag_registered dbt_build_bridge

airflow dags unpause load_bridge
airflow dags unpause dbt_build_bridge
airflow dags trigger load_bridge

wait_for "load_bridge success" dag_succeeded load_bridge
wait_for "dbt_build_bridge success" dag_succeeded dbt_build_bridge

trino_count() {
    $DC exec -T trino trino --output-format TSV --execute "SELECT count(*) FROM $1" | tr -d '[:space:]'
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
