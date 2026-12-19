from datetime import date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app import db

app = FastAPI(title="Meter Data Service")
STATIC_DIR = Path(__file__).parent / "static"
app.mount(
    "/static",
    StaticFiles(directory=STATIC_DIR),
    name="static"
)

@app.on_event("startup")
def startup():
    db.init_db()
    
@app.get("/health")
def health() -> dict:
    return {"status": "ok", "db": "ok" if db.ping() else "unreachable"}

# testing endpoint to fetch all customers from the database
@app.get("/customers")
def get_customers():
    return db.get_customers()

# TODO: GET /runs/{date}
@app.get("/runs/{run_date}")
def get_run(run_date: date):
    results = db.get_run_status(run_date)

    if not results:
        raise HTTPException(
            status_code=404,
            detail="No ingestion results found for this date"
        )

    expected_readings = get_expected_readings(run_date)

    customers = []
    total_missing_readings = 0

    for row in results:
        actual_readings = row["actual_readings"]

        # Missing readings are unknown if the customer
        # has never had a successful fetch.
        if row["ever_succeeded"]:
            missing_readings = max(
                expected_readings - actual_readings,
                0
            )
            total_missing_readings += missing_readings
        else:
            missing_readings = None

        customers.append({
            "customer_id": row["customer_id"],
            "meter_id": row["meter_id"],
            "succeeded": row["succeeded"],
            "last_error": row["last_error"],
            "actual_readings": actual_readings,
            "expected_readings": expected_readings,
            "missing_readings": missing_readings,
        })

    succeeded = sum(1 for row in results if row["succeeded"])
    failed = len(results) - succeeded

    return {
        "date": run_date,
        "total_customers": len(results),
        "succeeded": succeeded,
        "failed": failed,
        "total_missing_readings": total_missing_readings,
        "customers": customers,
    }

# TODO: GET /customers/{id}/usage?date=YYYY-MM-DD
@app.get("/customers/{customer_id}/usage")
def get_customer_usage(
    customer_id: int,
    date: date = Query(...)
):
    customers = db.get_customers()
    customer_exists = any(
        customer["id"] == customer_id
        for customer in customers
    )
    if not customer_exists:
        raise HTTPException(
            status_code=404,
            detail="Customer not found"
        )
    readings = db.get_customer_readings(customer_id, date)

    return {
        "customer_id": customer_id,
        "date": date,
        "total_readings": len(readings),
        "total_kwh": round(
            sum(float(reading["kwh"]) for reading in readings),
            3
        ),
        "readings": readings
    }

# TODO: the dashboard (served from here or as its own service, your choice)
@app.get("/", include_in_schema=False)
def dashboard():
    return FileResponse(STATIC_DIR / "index.html")

# for testing purposes, an endpoint to get all available run dates
@app.get("/runs")
def get_available_run_dates():
    results = db.get_available_run_dates()

    return [
        row["local_date"].isoformat()
        for row in results
    ]

# resusable function to calculate the expected number of readings for a given date
def get_expected_readings(local_date: date) -> int:
    timezone = ZoneInfo("America/Los_Angeles")

    start = datetime.combine(
        local_date,
        time.min,
        tzinfo=timezone
    )

    end = datetime.combine(
        local_date + timedelta(days=1),
        time.min,
        tzinfo=timezone
    )

    duration = end.astimezone(ZoneInfo("UTC")) - start.astimezone(
        ZoneInfo("UTC")
    )

    return int(duration.total_seconds() // 900)