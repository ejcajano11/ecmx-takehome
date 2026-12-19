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

        # add follow up column to track if a customer has ever had a successful fetch
        c.execute("""
            ALTER TABLE fetch_status
            ADD COLUMN IF NOT EXISTS ever_succeeded BOOLEAN NOT NULL DEFAULT FALSE;
        """)

        c.execute("""
            UPDATE fetch_status
            SET ever_succeeded = succeeded
            WHERE ever_succeeded = FALSE AND succeeded = TRUE;
        """)

# insert or update a customer record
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

# insert or update readings for a customer on a specific date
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

# insert or update the fetch status for a customer on a specific date
def upsert_fetch_status(customer_id, local_date, succeeded, last_error=None):
    with connect() as conn:
        conn.execute(
            """
            INSERT INTO fetch_status (
                customer_id,
                local_date,
                succeeded,
                last_error,
                fetched_at,
                ever_succeeded
            )
            VALUES (%s, %s, %s, %s, now(), %s)

            ON CONFLICT (customer_id, local_date)
            DO UPDATE SET
                succeeded = EXCLUDED.succeeded,
                last_error = EXCLUDED.last_error,
                fetched_at = now(),
                ever_succeeded =
                    fetch_status.ever_succeeded OR EXCLUDED.succeeded;
            """,
            (customer_id, local_date, succeeded, last_error, succeeded)
        )            

# to get all customers - to check if api is working and to get list of customers for ingestion
def get_customers():
    with connect() as conn:
        return conn.execute(
            """
            SELECT id, meter_id, city
            FROM customers
            ORDER BY id;
            """
        ).fetchall()

# to get all available run dates for which we have ingestion results
def get_available_run_dates():
    with connect() as conn:
        return conn.execute(
            """
            SELECT DISTINCT local_date
            FROM fetch_status
            ORDER BY local_date DESC;
            """
        ).fetchall()

def get_run_status(local_date):
    with connect() as conn:
        return conn.execute(
            """
            SELECT
                c.id AS customer_id,
                c.meter_id,
                fs.succeeded,
                fs.ever_succeeded,
                fs.last_error,
                COUNT(r.interval_start) AS actual_readings
            FROM fetch_status fs
            JOIN customers c
                ON c.id = fs.customer_id
            LEFT JOIN readings r
                ON r.customer_id = c.id
                AND r.local_date = fs.local_date
            WHERE fs.local_date = %s
            GROUP BY
                c.id,
                c.meter_id,
                fs.succeeded,
                fs.ever_succeeded,
                fs.last_error
            ORDER BY c.id;
            """,
            (local_date,)
        ).fetchall()

# to get readings for a specific customer on a specific date
def get_customer_readings(customer_id, local_date):
    with connect() as conn:
        return conn.execute(
            """
            SELECT
                meter_id,
                interval_start,
                local_date,
                kwh,
                revision
            FROM readings
            WHERE customer_id = %s
              AND local_date = %s
            ORDER BY interval_start;
            """,
            (customer_id, local_date)
        ).fetchall()


def ping() -> bool:
    try:
        with connect() as conn:
            conn.execute("SELECT 1")
        return True
    except psycopg.Error:
        return False
