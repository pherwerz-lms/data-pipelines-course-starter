-- The database of the delivery company, as its application uses it.
-- PostgreSQL runs the files of this folder once, when its volume is still empty.
CREATE DATABASE delivery;
CREATE ROLE airflow LOGIN PASSWORD 'airflow';
CREATE DATABASE airflow OWNER airflow;

\connect delivery

CREATE TABLE customers (
    id text PRIMARY KEY, full_name text NOT NULL, phone text NOT NULL, area text NOT NULL,
    created timestamp NOT NULL, updated timestamp NOT NULL
);
CREATE TABLE products (id text PRIMARY KEY, name text NOT NULL, cat text NOT NULL, price numeric(12, 2) NOT NULL);
CREATE TABLE riders (id text PRIMARY KEY, full_name text NOT NULL, vehicle text NOT NULL, started date NOT NULL);
CREATE TABLE orders (
    id text PRIMARY KEY, cust_id text NOT NULL, rider_id text, created timestamp NOT NULL,
    status text NOT NULL, fee numeric(12, 2) NOT NULL, updated timestamp NOT NULL
);
CREATE INDEX ON orders (updated);
CREATE TABLE order_lines (
    order_id text NOT NULL REFERENCES orders, line integer NOT NULL, product_id text NOT NULL REFERENCES products,
    qty integer NOT NULL, unit_price numeric(12, 2) NOT NULL, discount numeric(12, 2) NOT NULL,
    PRIMARY KEY (order_id, line)
);

-- A user that can look and not touch. The pipeline signs in with it.
CREATE ROLE reader LOGIN PASSWORD 'reader';
GRANT USAGE ON SCHEMA public TO reader;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO reader;
ALTER ROLE reader SET default_transaction_read_only = on;
