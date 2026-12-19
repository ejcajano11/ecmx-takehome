from fastapi import FastAPI

from app import db
from datetime import date
from fastapi import FastAPI, HTTPException, Query

app = FastAPI(title="Meter Data Service")

@app.on_event("startup")
def startup():
    db.init_db()
    
@app.get("/health")
def health() -> dict:
    return {"status": "ok", "db": "ok" if db.ping() else "unreachable"}

# TODO: GET /runs/{date}
@app.get("/customers")
def get_customers():
    return db.get_customers()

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
