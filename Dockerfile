FROM apache/airflow:3.1.0-python3.12

ARG AIRFLOW_VERSION=3.1.0
ARG PYTHON_VERSION=3.12

COPY pyproject.toml README.md /opt/bridge-elt/
COPY include/bridge_elt /opt/bridge-elt/include/bridge_elt

# TODO: drop the git URL once ber-central-schema is published to PyPI.
RUN pip install --no-cache-dir \
    --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-${AIRFLOW_VERSION}/constraints-${PYTHON_VERSION}.txt" \
    "ber-central-schema @ git+https://github.com/doe-bridge/bridge-central-schema.git" \
    /opt/bridge-elt
