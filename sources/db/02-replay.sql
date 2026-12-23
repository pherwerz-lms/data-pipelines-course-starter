-- What will happen in the practice world, and when. world.py moves the tables of the shop
-- to the start of a day. A real source has nothing like this. Do not read it in your pipeline.
\connect delivery

CREATE SCHEMA replay;
CREATE TABLE replay.products (LIKE public.products, seen timestamp, gone boolean);
CREATE TABLE replay.riders (LIKE public.riders, seen timestamp, gone boolean);
CREATE TABLE replay.customers (LIKE public.customers, seen timestamp, gone boolean);
CREATE TABLE replay.orders (LIKE public.orders, seen timestamp, gone boolean);
CREATE TABLE replay.order_lines (LIKE public.order_lines);

COPY replay.products FROM '/sources/products.csv' (FORMAT csv, HEADER);
COPY replay.riders FROM '/sources/riders.csv' (FORMAT csv, HEADER);
COPY replay.customers FROM '/sources/customers.csv' (FORMAT csv, HEADER);
COPY replay.orders FROM '/sources/orders.csv' (FORMAT csv, HEADER);
COPY replay.order_lines FROM '/sources/order_lines.csv' (FORMAT csv, HEADER);

CREATE PROCEDURE replay.move_to(today timestamp) LANGUAGE plpgsql AS $$
BEGIN
    TRUNCATE public.order_lines, public.orders, public.customers, public.products, public.riders;
    INSERT INTO public.products SELECT id, name, cat, price
        FROM (SELECT DISTINCT ON (id) * FROM replay.products WHERE seen < today ORDER BY id, seen DESC) AS newest WHERE NOT gone;
    INSERT INTO public.riders SELECT id, full_name, vehicle, started
        FROM (SELECT DISTINCT ON (id) * FROM replay.riders WHERE seen < today ORDER BY id, seen DESC) AS newest WHERE NOT gone;
    INSERT INTO public.customers SELECT id, full_name, phone, area, created, updated
        FROM (SELECT DISTINCT ON (id) * FROM replay.customers WHERE seen < today ORDER BY id, seen DESC) AS newest WHERE NOT gone;
    INSERT INTO public.orders SELECT id, cust_id, rider_id, created, status, fee, updated
        FROM (SELECT DISTINCT ON (id) * FROM replay.orders WHERE seen < today ORDER BY id, seen DESC) AS newest WHERE NOT gone;
    INSERT INTO public.order_lines SELECT lines.* FROM replay.order_lines AS lines JOIN public.orders ON orders.id = lines.order_id;
END $$;

CALL replay.move_to('2026-07-08');
ANALYZE;
