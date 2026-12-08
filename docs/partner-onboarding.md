# Partner ingest: layout, ownership, and the data contract

One repo, shared utilities, distributed labor. Every partner's data maps to
the **BRIDGE central schema** — the destination tables are always the
LinkML-generated, contract-enforced tables (`measurement`, ...), never
partner-shaped marts. What partners own is the **work of getting there**:

- **T (their primary role):** partners are codeowners of the transform step —
  the dbt models and DAG wiring that map their raw tables onto the BRIDGE
  schema classes. They know their data; we provide the target shape and the
  generated test suite that says when the mapping is right.
- **E (helping hands):** partners co-write the extract from their source
  systems, using the ingest hooks below, since they know their own APIs,
  dumps, and quirks.

The flow for a partner `<p>`:

```
partner source ──(ingest hook)──▶ raw_<p> Iceberg tables   [EL: partner + platform]
raw_<p> ──(partner dbt models)──▶ BRIDGE schema tables      [T: partner codeowners]
BRIDGE tables ──(generated LinkML tests + contracts)──▶ ✓   [validation: platform]
```

## Ingest hooks (the E)

`include/bridge_elt/hooks/` provides reusable extract patterns; a partner EL
pipeline is a few lines of wiring around one of them. Each is a dlt resource
factory that lands raw rows, untouched, in `raw_<p>`:

| Hook | Pattern | Contract with the partner |
| --- | --- | --- |
| `hooks/s3_ingest.py` | Partner drops files into an agreed S3 ingest bucket; we pick them up | bucket/prefix + file format (jsonl/csv/tsv/json) |
| `hooks/api_bolus.py` | We download a zipped file bolus from a partner API endpoint | URL, auth token env var, zip member formats |
| `hooks/rest_api.py` | We page through the partner's JSON REST API | endpoint, pagination, auth |

Each hook's module docstring shows the wiring. Whatever the hook, the contract
is an agreed, **named** delivery — never open access into a partner's systems,
and never `select * from <table>` across their schema ("just dump your
database" means their next schema change breaks us silently, with no
transformation protocol, agreement, or handoff to fall back on).

The best contract of all is **the partner delivering data already conformant
to the BRIDGE schema**: for user facilities and big labs the transform happens
on their end, their T models here are nearly pass-through, and our EL is
essentially copying into the production deployment. We still run the generated
LinkML/dbt tests after load — validation of the ELT as a whole, against the
schema, happens locally to the BRIDGE system regardless of who transformed.

## Where partner code lives

A partner's pipeline spans the repo's three trees. For a partner `<p>`
(e.g. `nmdc`, `emsl`):

| Concern | Path | Owned by |
| --- | --- | --- |
| Extract wiring around the hooks | `include/bridge_elt/partners/<p>/` | partner maintainers |
| DAGs (scheduling + wiring only) | `dags/partners/<p>/` | partner maintainers |
| Transform: dbt models mapping raw_<p> → BRIDGE schema | `include/dbt/models/partners/<p>/` | partner maintainers |
| Partner tests | `tests/partners/<p>/` | partner maintainers |
| Hooks, schema codegen, generated tests, compose stack, common tests | everything else | platform group |

Ownership is enforced in `.github/CODEOWNERS`. Common tests at the root of
`tests/` **always must pass** for every PR, whoever opens it; partner tests
are owned and maintained by that partner's codeowners.

The `dags/bridge/` pipeline is the reference implementation of the load →
register → dbt build shape; partner DAGs copy it, swapping in their hook and
their dbt selector (`--select source:raw_<p>+`).

## Why the contract matters

This setup breaks if there is no contract on continued maintenance. The point
of this layout is to set up the process now — partner codeowners who keep
their folder green — rather than making big claims and opening wide access up
front that one or two BRIDGE ETL developers can't support long term. Data
platforms are cumulative: nothing ever goes away, things only get added, and
there is no "go back and refactor later."

## Test severity: info vs warn vs fail

Generated and hand-written dbt tests should declare one of three levels:

- **fail** (dbt `severity: error`, the default) — schema violations: wrong
  types, broken identifiers, failed `exactly_one_of`/`any_of` conditions.
  Blocks the pipeline.
- **warn** (dbt `severity: warn`) — quality degradation that shouldn't stop
  the load: `recommended` slots missing, pattern mismatches on free-text-ish
  fields. Surfaces in logs/alerts, pipeline continues.
- **info** — not a dbt test; record it as a metric (row counts, null rates)
  rather than a test that can page someone.

When adding a partner, write down which failure modes land where; defaults to
fail if undocumented.

## Open questions tracked here

- **Embargoed data**: not yet handled in this repo. Likely a separate schema
  per embargo state with lakehouse-level grants, never a repo-level concern.
  Do not load embargoed data until this is designed.
- **Long-term funding of import maintenance** vs keeping BRIDGE small: the
  per-partner CODEOWNERS model is the hedge — each integration carries its own
  maintainers.

## Onboarding checklist

1. Agree the contract: which hook (S3 drop, API bolus, REST API — or
   schema-conformant delivery), which named tables/files, what cadence.
   Record it in `include/bridge_elt/partners/<p>/README.md` or the package
   docstring.
2. Add the four `<p>` folders (copy an existing partner) and a CODEOWNERS
   entry naming the partner's GitHub handles.
3. If the partner's data needs BRIDGE classes not generated yet, add them to
   `TABLES` in `include/bridge_elt/schema_codegen.py` and run `just codegen`.
4. **EL**: wire a hook into a dlt pipeline landing in `raw_<p>`, register the
   Iceberg tables, emit a `lakehouse://raw/<p>` Dataset (copy
   `dags/bridge/load_bridge.py`).
5. **T** (partner-owned): dbt models under `models/partners/<p>/` mapping
   `source('raw_<p>', ...)` onto the BRIDGE schema tables; the generated
   contracts and tests are the acceptance criteria.
6. Unit-test the extractor and any mapping helpers in `tests/partners/<p>/`;
   common tests must stay green.
