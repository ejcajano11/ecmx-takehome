"""Ingestion command.

    python -m ingest --date 2026-11-01

Inside Docker:

    docker compose run --rm app python -m ingest --date 2026-11-01
"""

import argparse
import datetime as dt
import os
import time
import httpx
from app import db

UTILITY_API_BASE_URL = os.getenv("UTILITY_API_BASE_URL", "http://localhost:8000")

def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="ingest", description="Ingest one day of meter reads.")
    parser.add_argument("--date", required=True, type=dt.date.fromisoformat, help="Local date, YYYY-MM-DD")
    parser.add_argument("--all", action="store_true", help="refetch all customers, including successful ones")
    return parser.parse_args(argv)

def request_json(client, url, params=None, attempts=5):
    last = None
    for attempt in range(attempts):
        try:
            r=client.get(url, params=params, timeout=10.0)
            if r.status_code == 404: 
                raise ValueError(r.json().get("detail","Not found"))
            r.raise_for_status()
            return r.json()
        except ValueError:
            raise
        except httpx.HTTPError as e:
            last=e
            if attempt < attempts-1: time.sleep(min(0.25 * (2**attempt), 3))
    raise RuntimeError(f"request failed after {attempts} attempts: {last}")

def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    print(f"TODO: ingest reads for {args.date}")
    print(f"Force ingestion: {args.all}")

    with httpx.Client(
        base_url=UTILITY_API_BASE_URL
    ) as client:

        customers = request_json(
            client,
            "/customers"
        )

        print(f"Retrieved {len(customers)} customers")

        for customer in customers:
            db.upsert_customer(customer)

        for customer in customers:
            customer_id = customer["id"]

            try:
                readings = request_json(
                    client,
                    f"/customers/{customer_id}/reads",
                    params={"date": args.date.isoformat()}
                )

                meter_readings = readings["reads"]

                db.upsert_readings(
                    customer_id=customer_id,
                    meter_id=customer["meter_id"],
                    local_date=args.date,
                    readings=meter_readings,
                )

                db.upsert_fetch_status(
                    customer_id=customer_id,
                    local_date=args.date,
                    succeeded=True,
                )

                print(
                    f"Customer {customer_id}: "
                    f"{len(meter_readings)} readings retrieved and saved"
                )

            except Exception as e:
                db.upsert_fetch_status(
                    customer_id=customer_id,
                    local_date=args.date,
                    succeeded=False,
                    last_error=str(e),
                )

                print(f"Customer {customer_id}: FAILED - {e}")


if __name__ == "__main__":
    main()
