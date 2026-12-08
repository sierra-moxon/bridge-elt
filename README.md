# bridge-elt

ELT into a **Starburst lakehouse**: **dlt** extracts and writes Parquet to S3,
the files are registered as **Iceberg** tables, and **dbt** (dbt-trino)
transforms and tests them as SQL inside Starburst/Trino. Trino is the only
engine that touches data after load. One entry point, `bridge-elt-run`, runs
the whole pipeline; schedule it with cron, CI, or an orchestrator when there
are enough pipelines to orchestrate. Everything runs in Docker: the `pipeline`
image is both the dev environment and the deployable artifact.

The **[BRIDGE central LinkML schema](https://github.com/doe-bridge/bridge-central-schema)
is the source of truth for destination tables**: dlt column hints, Iceberg DDL,
dbt sources, column-level data tests, singular constraint tests, and enforced
dbt contracts are all generated from it by `bridge-elt-codegen`, so load and
transform cannot drift from the schema (see "Schema-first transform" below).

Ingest work is organized **per partner**: every partner's data maps onto the
central schema, with partners as codeowners of the transform step (and
co-authors of the extract, via the reusable ingest hooks in
`src/bridge_elt/hooks/` — S3 ingest bucket, zipped API bolus, paginated
REST API). See [docs/partner-onboarding.md](docs/partner-onboarding.md) for
the layout, CODEOWNERS model, and the data contract.

## Quick start

Requirements: Docker (with compose) and [just](https://github.com/casey/just).
Nothing else — no Python, no uv on the host. No external lakehouse needed:
compose bundles Trino and SeaweedFS (S3) with an Iceberg JDBC catalog, and the
`pipeline` service runs all Python.

```sh
cp .env.example .env   # defaults target the bundled local lakehouse
just up                # start Trino + SeaweedFS + catalog Postgres
just run               # dlt load → Iceberg registration → codegen → dbt run + test
```

- Trino UI: <http://localhost:8081>
- SeaweedFS file browser: <http://localhost:8889> (browse the Parquet/Iceberg files)

For a Starburst cluster: skip `just up`, uncomment and set `TRINO_HOST`,
`TRINO_PORT`, `TRINO_PASSWORD`, `TRINO_AUTH=ldap` and the S3 vars in `.env`,
then `just run`.

Day-to-day (all in the pipeline container; `src/`, `dbt/`, and `tests/` are
bind-mounted, so code edits apply without a rebuild — only dependency changes
rebuild the image):

```sh
just test         # unit tests
just lint         # ruff check + format check
just codegen      # regenerate dbt artifacts from the LinkML schema
just integration  # end-to-end: stack up, pipeline run, row-count asserts
just lock         # re-resolve uv.lock after editing pyproject.toml
just shell        # bash inside the pipeline container
```

For IDE autocomplete and debugging, either open the repo in the devcontainer
(`.devcontainer/`, same image) or create an optional host virtualenv with
`just install` (requires [uv](https://docs.astral.sh/uv/)); both use the same
`uv.lock`.

## Layout

```
bridge-elt/
├── pyproject.toml          # deps + ruff/pytest config
├── justfile                # up / run / test / lint / codegen / integration
├── Dockerfile              # the pipeline image: dev environment + deployable
├── .devcontainer/          # IDE-in-container setup (same image)
├── docker-compose.yaml     # local lakehouse + pipeline service
├── local_env/              # Trino catalog config + Iceberg catalog init SQL
├── .env.example            # all configuration, no real values
├── .github/CODEOWNERS      # platform group + per-partner ownership
├── docs/partner-onboarding.md  # partner layout, contract, test severity
├── src/bridge_elt/         # Python package
│   ├── hooks/              #   ingest hooks: s3_ingest, api_bolus, rest_api
│   ├── sources/            #   shared dlt sources
│   ├── partners/           #   partner-owned EL code
│   ├── pipelines.py        #   dlt pipeline runners
│   ├── lakehouse.py        #   Iceberg DDL + add_files registration
│   ├── schema_codegen.py   #   LinkML → DDL, dbt sources/tests/contracts
│   └── run.py              #   bridge-elt-run entry point
├── dbt/                    # dbt project (dbt-trino)
│   ├── models/bridge/      #   generated — do not edit
│   ├── models/partners/    #   partner-owned models
│   └── tests/generated/    #   generated singular tests
└── tests/
    ├── test_schema_codegen.py  # includes generated-file drift check
    ├── test_hooks.py
    ├── test_lakehouse.py
    └── partners/               # partner-owned tests
```

## Schema-first transform

[ber_central_schema](https://github.com/doe-bridge/bridge-central-schema) is a
normal PyPI-style dependency (resolved from GitHub via `[tool.uv.sources]` only
until it is published to PyPI). One `SchemaView` walk in
`src/bridge_elt/schema_codegen.py` generates, per class in its `TABLES` map:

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

Generated files are committed under `dbt/models/bridge/` and
`dbt/tests/generated/`; CI fails if they drift from the schema
(`just codegen` regenerates them). `bridge-elt-run` also regenerates before
every `dbt run`, so production never transforms against a stale shape.
To onboard another class, add it to `TABLES` in `schema_codegen.py` and rerun
`just codegen`.

## Principles

- **One lock file, one image, every environment.** `uv.lock` drives the
  pipeline image (`uv sync --frozen`); dev, CI, and deployment run the same
  artifact, so there is no second dependency resolution to drift.
- **Idempotent runs**: `write_disposition="replace"` in dlt plus
  `CREATE OR REPLACE TABLE` + `add_files` on registration — rerunning
  `bridge-elt-run` converges to the same state.
- **Secrets never in git.** `.env.example` documents every variable; real
  values live in `.env` (gitignored, loaded by `just`) and reach dlt as
  `DESTINATION__*` env vars and dbt/Trino via `env_var()` in `profiles.yml`.
- **`dbt test` always runs right after `dbt run`** — data-quality failures
  fail the pipeline loudly.
- **Never `select *` across a partner's schema** — every handoff is an agreed,
  named set of tables with an enforced shape (see the partner contract).

## Onboarding a partner

See [docs/partner-onboarding.md](docs/partner-onboarding.md) — in short: agree
the contract mode, create the three partner folders (copy the `bridge`
pipeline's shape), add CODEOWNERS entries, add the partner's classes to
`TABLES` if needed, and keep the common tests green.
