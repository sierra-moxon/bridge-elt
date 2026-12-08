# Partner dbt models — the T step

One folder per ingest partner, owned by that partner's codeowners. Models here
map that partner's raw tables (`source('raw_<partner>', ...)`) **onto the
BRIDGE central schema classes** — the destination shape is always the
LinkML-generated, contract-enforced tables, never partner-shaped marts. The
generated tests under `tests/generated/` are the acceptance criteria for the
mapping.

Partners delivering data already conformant to the BRIDGE schema need nearly
pass-through models here. Either way, declare the partner's raw tables as a
dbt source with explicit columns: never `select *` across a partner schema.

See docs/partner-onboarding.md.
