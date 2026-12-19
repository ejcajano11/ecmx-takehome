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

def ping() -> bool:
    try:
        with connect() as conn:
            conn.execute("SELECT 1")
        return True
    except psycopg.Error:
        return False
