# Partner dbt models

One folder per ingest partner, owned by that partner's codeowners. Models here
transform that partner's raw tables toward the BRIDGE schema (contract mode 2
in docs/partner-onboarding.md); partners delivering schema-conformant data
(mode 1) may need no models at all — just the generated tests. Declare each
partner's raw tables as a dbt source with explicit columns: never
`select *` across a partner schema.
