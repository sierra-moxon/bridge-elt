# bridge-elt

ELT pipelines: **dlt** loads raw data into the warehouse, **dbt** transforms it
in SQL, **Airflow** orchestrates, and **Airflow Datasets/Assets** chain DAGs
together (no Kafka needed until external systems push events faster than
polling tolerates).

The **[BRIDGE central LinkML schema](https://github.com/doe-bridge/bridge-central-schema)
is the source of truth for destination tables**: dlt column hints, dbt sources,
column-level data tests, singular constraint tests, and enforced dbt contracts
are all generated from it by `bridge-elt-codegen`, so load and transform cannot
drift from the schema (see "Schema-first transform" below).

## Quick start

Requirements: Docker (with compose), [uv](https://docs.astral.sh/uv/),
[just](https://github.com/casey/just).

```sh
cp .env.example .env   # edit it
just up                # build + start Airflow and the warehouse
```

Airflow UI: <http://localhost:8080> (credentials from your `.env`).
Unpause `load_example` and `load_bridge` — when a load finishes, its dbt DAG
triggers automatically via a dataset (`warehouse://raw/example`,
`warehouse://raw/bridge`), runs `dbt run`, then `dbt test`.

For local development outside Docker:

```sh
just install   # uv sync — creates .venv with the package + dev deps
just test      # unit tests + DAG integrity test
just lint      # ruff check + format check
```

## Layout

```
bridge-elt/
├── pyproject.toml          # uv-managed; deps + dev deps + ruff/pytest config
├── justfile                # just up / down / test / lint / dbt-run
├── Dockerfile              # extends apache/airflow, installs bridge_elt
├── docker-compose.yaml     # LocalExecutor stack + a postgres warehouse
├── .env.example            # every secret, documented, no real values
├── dags/
│   ├── common.py           # shared defaults: alert emails, retry policy, Assets
│   ├── example/            # one folder per source system; teams own their folder
│   │   ├── load_example.py # EL: dlt load, emits a Dataset on success
│   │   └── dbt_build.py    # T: dbt run + dbt test, triggered by that Dataset
│   └── bridge/             # schema-first pipeline (ber_central_schema)
│       ├── load_bridge.py          # EL: dlt load with LinkML-derived column hints
│       └── dbt_build_bridge.py     # T: codegen → dbt run → dbt test
├── include/
│   ├── bridge_elt/         # a real installable package: the actual logic
│   │   ├── sources/        #   dlt sources (API extractors), one module each
│   │   ├── pipelines.py    #   pipeline runners called from DAG tasks
│   │   └── schema_codegen.py  # LinkML schema → dbt sources/tests/contracts
│   └── dbt/                # the dbt project (staging views → mart tables)
│       ├── models/bridge/  #   GENERATED from the LinkML schema — do not edit
│       └── tests/generated/ #  GENERATED singular constraint tests
└── tests/
    ├── test_dag_integrity.py   # catches DAG import errors/cycles in CI
    ├── test_schema_codegen.py  # codegen unit tests + generated-file drift check
    └── test_sources.py         # plain pytest, no Airflow needed
```

## Schema-first transform

[ber_central_schema](https://github.com/doe-bridge/bridge-central-schema) is a
normal PyPI-style dependency (resolved from GitHub via `[tool.uv.sources]` only
until it is published to PyPI). One `SchemaView` walk in
`include/bridge_elt/schema_codegen.py` generates, per class in its `TABLES` map:

| LinkML construct | Enforced by |
| --- | --- |
| slot ranges (`string`, `double`, `uriorcurie`, custom types) | dlt column hints at load time + enforced dbt contracts on staging models |
| `identifier: true` | generated dbt `unique` + `not_null` tests |
| `required: true` | generated dbt `not_null` test |
| enum range | generated dbt `accepted_values` test |
| class range (foreign key) | generated dbt `relationships` test |
| `minimum_value` / `maximum_value` | generated singular SQL range tests |
| `pattern` (slot- or type-level regex) | generated singular SQL regex tests |
| class-level `exactly_one_of` / `any_of` | generated singular SQL tests |

Generated files are committed under `include/dbt/models/bridge/` and
`include/dbt/tests/generated/`; CI fails if they drift from the schema
(`just codegen` regenerates them). The `dbt_build_bridge` DAG also regenerates
before every `dbt run`, so production never transforms against a stale shape.
To onboard another class, add it to `TABLES` in `schema_codegen.py` and rerun
`just codegen`.

## Principles

- **DAG files are thin; logic lives in `include/bridge_elt/`.** Contributors
  test their extractor with plain pytest and only touch Airflow for wiring.
- **No work at DAG-file top level** — files are parsed every ~30 seconds.
- **Idempotent tasks**: `write_disposition="replace"` (or merge) in dlt,
  `catchup=False` and `max_active_runs=1` on every DAG (enforced by a test).
- **Secrets never in git.** `.env.example` documents every variable; real
  values live in `.env` (gitignored) and reach Airflow as `AIRFLOW_CONN_*`
  env vars, dlt as `DESTINATION__*` env vars, and dbt via `env_var()` in
  `profiles.yml`.
- **`dbt test` always runs right after `dbt run`** — data-quality failures
  fail the pipeline loudly.
- **Schedules first, Datasets for DAG-to-DAG dependencies**, Kafka only when
  genuinely event-driven from outside the orchestrator.

## Adding a new source

1. Create `include/bridge_elt/sources/<source>.py` with a `@dlt.source`.
2. Add a unit test in `tests/`.
3. Create `dags/<source>/load_<source>.py` (copy `dags/example/load_example.py`),
   pointing at your source and emitting its own Dataset.
4. Add staging models + a sources.yml entry under `include/dbt/models/staging/`,
   marts under `models/marts/`, with tests in `schema.yml`.
