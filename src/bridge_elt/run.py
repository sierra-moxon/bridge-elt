"""Pipeline entry point: dlt load -> Iceberg registration -> codegen -> dbt
run -> dbt test. Installed as `bridge-elt-run`; schedule it with cron, CI, or
any orchestrator."""

import argparse
import os
import subprocess
from pathlib import Path

from bridge_elt.lakehouse import register_raw_tables
from bridge_elt.pipelines import run_bridge_pipeline
from bridge_elt.schema_codegen import generate


def dbt(dbt_dir: Path, *args: str) -> None:
    subprocess.run(
        ["dbt", *args, "--project-dir", str(dbt_dir), "--profiles-dir", str(dbt_dir)],
        check=True,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--dbt-dir",
        type=Path,
        default=Path(os.environ.get("DBT_PROJECT_DIR", "dbt")),
        help="dbt project directory (default: $DBT_PROJECT_DIR or ./dbt)",
    )
    parser.add_argument(
        "--select",
        default="source:raw_bridge+",
        help="dbt selector for run and test (default: source:raw_bridge+)",
    )
    args = parser.parse_args()

    print(run_bridge_pipeline())
    for table in register_raw_tables(dataset="raw_bridge"):
        print(f"registered {table}")
    generate(args.dbt_dir)
    dbt(args.dbt_dir, "run", "--select", args.select)
    dbt(args.dbt_dir, "test", "--select", args.select)


if __name__ == "__main__":
    main()
