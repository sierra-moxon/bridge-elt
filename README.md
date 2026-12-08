# bridge-elt

ELT into a **Starburst lakehouse**: **dlt** extracts and writes Parquet to S3,
the files are registered as **Iceberg** tables, **dbt** (dbt-trino) transforms
and tests them as SQL inside Starburst/Trino, **Airflow** orchestrates, and
**Airflow Datasets/Assets** chain DAGs together (no Kafka needed until
external systems push events faster than polling tolerates). Trino is the only
engine that touches data after load.

The **[BRIDGE central LinkML schema](https://github.com/doe-bridge/bridge-central-schema)
is the source of truth for destination tables**: dlt column hints, Iceberg DDL,
dbt sources, column-level data tests, singular constraint tests, and enforced
dbt contracts are all generated from it by `bridge-elt-codegen`, so load and
transform cannot drift from the schema (see "Schema-first transform" below).

Ingest work is organized **per partner**: every partner's data maps onto the
central schema, with partners as codeowners of the transform step (and
co-authors of the extract, via the reusable ingest hooks in
`include/bridge_elt/hooks/` — S3 ingest bucket, zipped API bolus, paginated
REST API). See [docs/partner-onboarding.md](docs/partner-onboarding.md) for
the layout, CODEOWNERS model, and the data contract.

## Quick start

Requirements: Docker (with compose), [uv](https://docs.astral.sh/uv/),
[just](https://github.com/casey/just), and a lakehouse to point at — either a
real Starburst cluster or, for local development, the
[lakehouse-elt-workshop](https://github.com/doe-bridge/lakehouse-elt-workshop)
compose stack (Trino + S3) running on the same machine.

```sh
cp .env.example .env   # point TRINO_* and the S3 vars at your lakehouse
just up                # build + start Airflow
```

Airflow UI: <http://localhost:8080> (credentials from your `.env`).
Unpause `load_bridge` — it writes Parquet to S3 and registers the Iceberg
tables; when it finishes, `dbt_build_bridge` triggers automatically via the
`lakehouse://raw/bridge` dataset, regenerates from the schema, then runs
`dbt run` and `dbt test`.

For local development outside Docker:

```sh
just install   # uv sync — creates .venv with the package + dev deps
just test      # unit tests + DAG integrity test
just lint      # ruff check + format check
just codegen   # regenerate dbt artifacts from the LinkML schema
```

## Layout

```
bridge-elt/
├── pyproject.toml          # uv-managed; deps + dev deps + ruff/pytest config
├── justfile                # just up / down / test / lint / codegen / dbt-run
├── Dockerfile              # extends apache/airflow, installs bridge_elt
├── docker-compose.yaml     # Airflow on LocalExecutor; data lives in Starburst
├── .env.example            # every secret, documented, no real values
├── .github/CODEOWNERS      # platform group + per-partner ownership
├── docs/partner-onboarding.md  # partner layout, contract, test severity
├── dags/
│   ├── common.py           # shared defaults: alert emails, retry policy, Assets
│   ├── bridge/             # the schema-first reference pipeline
│   │   ├── load_bridge.py          # EL: dlt → S3 Parquet → Iceberg add_files
│   │   └── dbt_build_bridge.py     # T: codegen → dbt run → dbt test
│   └── partners/           # one folder per ingest partner (nmdc/, emsl/, ...)
├── include/
│   ├── bridge_elt/         # a real installable package: the actual logic
│   │   ├── hooks/          #   reusable ingest hooks: s3_ingest, api_bolus, rest_api
│   │   ├── sources/        #   dlt sources, one module each
│   │   ├── partners/       #   per-partner EL wiring, owned via CODEOWNERS
│   │   ├── pipelines.py    #   pipeline runners called from DAG tasks
│   │   ├── lakehouse.py    #   Trino: Iceberg DDL + add_files registration
│   │   └── schema_codegen.py  # LinkML schema → DDL/dbt sources/tests/contracts
│   └── dbt/                # the dbt project (dbt-trino)
│       ├── models/bridge/  #   GENERATED from the LinkML schema — do not edit
│       ├── models/partners/ #  per-partner models
│       └── tests/generated/ #  GENERATED singular constraint tests
└── tests/
    ├── test_dag_integrity.py   # catches DAG import errors/cycles in CI
    ├── test_schema_codegen.py  # codegen unit tests + generated-file drift check
    └── partners/               # per-partner tests
```

## Schema-first transform

[ber_central_schema](https://github.com/doe-bridge/bridge-central-schema) is a
normal PyPI-style dependency (resolved from GitHub via `[tool.uv.sources]` only
until it is published to PyPI). One `SchemaView` walk in
`include/bridge_elt/schema_codegen.py` generates, per class in its `TABLES` map:

| LinkML construct | Enforced by |
| --- | --- |
| slot ranges (`string`, `double`, `uriorcurie`, custom types) | dlt column hints at load time + generated Iceberg DDL + enforced dbt contracts on staging models |
| `identifier: true` | generated dbt `unique` + `not_null` tests |
| `required: true` | generated dbt `not_null` test |
| enum range | generated dbt `accepted_values` test |
| class range (foreign key) | generated dbt `relationships` test |
| `minimum_value` / `maximum_value` | generated singular SQL range tests |
| `pattern` (slot- or type-level regex) | generated singular SQL `regexp_like` tests |
| class-level `exactly_one_of` / `any_of` | generated singular SQL tests |

Every generated test compiles to one set-based query over the whole table —
no rows leave the lakehouse for validation, which is what keeps it workable at
terabyte scale. Test severity levels (info/warn/fail) are described in
docs/partner-onboarding.md.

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
- **Idempotent tasks**: `write_disposition="replace"` in dlt plus
  `CREATE OR REPLACE TABLE` + `add_files` on registration, and
  `catchup=False` / `max_active_runs=1` on every DAG (enforced by a test).
- **Secrets never in git.** `.env.example` documents every variable; real
  values live in `.env` (gitignored) and reach dlt as `DESTINATION__*` env
  vars and dbt/Trino via `env_var()` in `profiles.yml`.
- **`dbt test` always runs right after `dbt run`** — data-quality failures
  fail the pipeline loudly.
- **Schedules first, Datasets for DAG-to-DAG dependencies**, Kafka only when
  genuinely event-driven from outside the orchestrator.
- **Never `select *` across a partner's schema** — every handoff is an agreed,
  named set of tables with an enforced shape (see the partner contract).

## Onboarding a partner

See [docs/partner-onboarding.md](docs/partner-onboarding.md) — in short: agree
the contract mode, create the four partner folders (copy the `bridge`
pipeline's shape), add CODEOWNERS entries, add the partner's classes to
`TABLES` if needed, and keep the common tests green.
