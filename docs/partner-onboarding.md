# Partner ingest: layout, ownership, and the data contract

One repo, shared utilities, distributed labor: the platform team owns the
shared machinery, each ingest partner owns their own folder. This file is the
map; the per-directory READMEs point back here.

## Where partner code lives

A partner's pipeline spans the repo's three trees. For a partner `<p>`
(e.g. `nmdc`, `emsl`):

| Concern | Path | Owned by |
| --- | --- | --- |
| Extract-load code (dlt sources, helpers) | `include/bridge_elt/partners/<p>/` | partner maintainers |
| DAGs (scheduling + wiring only) | `dags/partners/<p>/` | partner maintainers |
| Partner-specific dbt models | `include/dbt/models/partners/<p>/` | partner maintainers |
| Partner tests | `tests/partners/<p>/` | partner maintainers |
| Shared utils, schema codegen, compose stack, common tests | everything else | platform group |

Ownership is enforced in `.github/CODEOWNERS`. Common tests at the root of
`tests/` **always must pass** for every PR, whoever opens it; partner tests
are owned and maintained by that partner's codeowners.

The `dags/bridge/` + `include/bridge_elt/sources/bridge_measurements.py`
pipeline is the reference implementation: copy its shape into your partner
folders and replace the demo rows with your extractor.

## The data contract (read before writing any EL code)

Either extract-load is very intensive, or transform is very intensive — the
contract decides which side of the fence the work lands on:

1. **Preferred: the partner delivers data already conformant to the BRIDGE
   central schema.** This is the mode for user facilities and big labs: the
   transform happens on their end, and our extract-load is essentially copying
   it into the production deployment. We still run the generated LinkML/dbt
   tests on our side after load — validation of the ELT as a whole, against
   the schema, happens locally to the BRIDGE system regardless of who
   transformed.
2. **Fallback: we transform, from an agreed, named set of tables.** The
   partner states exactly what tables they are delivering and we enforce that
   shape at the boundary (dbt `sources` with columns + tests). Never
   `select * from <table>` across a partner's schema — "just dump your
   database" means their next schema change breaks us silently, with no
   transformation protocol, agreement, or handoff to fall back on.

Both modes break without a contract on continued maintenance. The point of
this layout is to set up the process now — partner codeowners who keep their
folder green — rather than making big claims and opening wide access up front
that one or two BRIDGE ETL developers can't support long term. Data platforms
are cumulative: nothing ever goes away, things only get added, and there is no
"go back and refactor later."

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
  per embargo state with warehouse-level grants, never a repo-level concern.
  Do not load embargoed data until this is designed.
- **Long-term funding of import maintenance** vs keeping BRIDGE small: the
  per-partner CODEOWNERS model is the hedge — each integration carries its own
  maintainers.

## Onboarding checklist

1. Agree the contract mode (schema-conformant delivery vs named-tables
   handoff) and record it in `include/bridge_elt/partners/<p>/README.md`.
2. Add the four `<p>` folders (copy an existing partner) and a CODEOWNERS
   entry naming the partner's GitHub handles.
3. If the partner's classes aren't generated yet, add them to `TABLES` in
   `include/bridge_elt/schema_codegen.py` and run `just codegen`.
4. Write the dlt source with `dlt_columns(...)` hints, the load DAG emitting a
   partner Dataset, and a dbt build DAG selecting `source:raw_<p>+`.
5. Unit-test the extractor in `tests/partners/<p>/`; common tests must stay
   green.
