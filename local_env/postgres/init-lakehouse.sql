-- Runs once, on first initialization of the postgres data volume
-- (docker-entrypoint-initdb.d). Creates the `lakehouse` database holding the
-- Iceberg JDBC catalog bookkeeping that the local Trino uses — separate from
-- Airflow's own metadata database. After `just nuke` it runs again fresh.
CREATE DATABASE lakehouse OWNER airflow;

\connect lakehouse

CREATE SCHEMA IF NOT EXISTS iceberg_catalog AUTHORIZATION airflow;

-- Iceberg JDBC catalog V1; Trino requires these tables to exist.
CREATE TABLE IF NOT EXISTS iceberg_catalog.iceberg_tables (
    catalog_name VARCHAR(255) NOT NULL,
    table_namespace VARCHAR(255) NOT NULL,
    table_name VARCHAR(255) NOT NULL,
    metadata_location VARCHAR(1000),
    previous_metadata_location VARCHAR(1000),
    iceberg_type VARCHAR(5),
    PRIMARY KEY (catalog_name, table_namespace, table_name)
);

CREATE TABLE IF NOT EXISTS iceberg_catalog.iceberg_namespace_properties (
    catalog_name VARCHAR(255) NOT NULL,
    namespace VARCHAR(255) NOT NULL,
    property_key VARCHAR(255) NOT NULL,
    property_value VARCHAR(1000),
    PRIMARY KEY (catalog_name, namespace, property_key)
);

GRANT ALL ON ALL TABLES IN SCHEMA iceberg_catalog TO airflow;
