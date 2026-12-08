# Partner DAGs

One folder per ingest partner (`nmdc/`, `emsl/`, ...), owned by that partner's
codeowners (`.github/CODEOWNERS`). DAGs here are thin wiring: scheduling
metadata plus calls into `include/bridge_elt/partners/<partner>/`. Copy the
shape of `dags/bridge/` (load DAG emitting a Dataset; dbt DAG triggered by it,
selecting only `source:raw_<partner>+`). See docs/partner-onboarding.md.
