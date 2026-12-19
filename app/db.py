"""Database connection helper. The schema is yours to design."""

import psycopg
from psycopg.rows import dict_row
from app.config import DATABASE_URL


def connect() -> psycopg.Connection:
    return psycopg.connect(DATABASE_URL, row_factory=dict_row)

def init_db():
    with connect() as c:
        c.execute("""
        CREATE TABLE IF NOT EXISTS customers (
          id INTEGER PRIMARY KEY, meter_id TEXT NOT NULL, city TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS fetch_status (
          customer_id INTEGER NOT NULL REFERENCES customers(id), local_date DATE NOT NULL,
          succeeded BOOLEAN NOT NULL, last_error TEXT, fetched_at TIMESTAMPTZ NOT NULL DEFAULT now(),
          PRIMARY KEY(customer_id, local_date)
        );
        CREATE TABLE IF NOT EXISTS readings (
          meter_id TEXT NOT NULL, interval_start TIMESTAMPTZ NOT NULL,
          customer_id INTEGER NOT NULL REFERENCES customers(id), local_date DATE NOT NULL,
          kwh NUMERIC(12,3) NOT NULL, revision INTEGER NOT NULL,
          PRIMARY KEY(meter_id, interval_start)
        );
        CREATE INDEX IF NOT EXISTS readings_customer_date_idx ON readings(customer_id, local_date);
        """)

def upsert_customer(customer):
    with connect() as conn:
        conn.execute(
            """
            INSERT INTO customers (
                id,
                meter_id,
                city
            )
            VALUES (%s, %s, %s)
            ON CONFLICT (id)
            DO UPDATE SET
                meter_id = EXCLUDED.meter_id,
                city = EXCLUDED.city;
            """,
            (
                customer["id"],
                customer["meter_id"],
                customer["city"]
            )
        )

def upsert_readings(customer_id, meter_id, local_date, readings):
    if not readings:
        return

    rows = [
        (
            meter_id,
            reading["interval_start"],
            customer_id,
            local_date,
            reading["kwh"],
            reading["revision"],
        )
        for reading in readings
    ]

    with connect() as conn:
        with conn.cursor() as cur:
            cur.executemany(
                """
                INSERT INTO readings (
                    meter_id,
                    interval_start,
                    customer_id,
                    local_date,
                    kwh,
                    revision
                )
                VALUES (%s, %s, %s, %s, %s, %s)

                ON CONFLICT (meter_id, interval_start)
                DO UPDATE SET
                    customer_id = EXCLUDED.customer_id,
                    local_date = EXCLUDED.local_date,
                    kwh = EXCLUDED.kwh,
                    revision = EXCLUDED.revision

                WHERE EXCLUDED.revision > readings.revision;
                """,
                rows,
            )

def get_customers():
    with connect() as conn:
        return conn.execute(
            """
            SELECT id, meter_id, city
            FROM customers
            ORDER BY id;
            """
        ).fetchall()

def ping() -> bool:
    try:
        with connect() as conn:
            conn.execute("SELECT 1")
        return True
    except psycopg.Error:
        return False
