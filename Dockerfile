FROM apache/airflow:3.1.0-python3.12

COPY --from=ghcr.io/astral-sh/uv:0.12.11 /uv /uvx /usr/local/bin/

COPY pyproject.toml uv.lock README.md /opt/bridge-elt/
COPY include/bridge_elt /opt/bridge-elt/include/bridge_elt

# Install exactly what uv.lock pins (ber-central-schema at its locked git
# commit included). The lock is resolved together with apache-airflow==3.1.0
# (dev group), so the pins are compatible with the base image.
RUN uv export --directory /opt/bridge-elt --frozen --no-dev --no-emit-project --no-hashes \
        -o /tmp/requirements.txt \
    && pip install --no-cache-dir -r /tmp/requirements.txt \
    && pip install --no-cache-dir --no-deps /opt/bridge-elt
