from fastapi import FastAPI

from app import db

app = FastAPI(title="Meter Data Service")

@app.on_event("startup")
def startup():
    db.init_db()
    
@app.get("/health")
def health() -> dict:
    return {"status": "ok", "db": "ok" if db.ping() else "unreachable"}

@app.get("/customers")
def get_customers():
    return db.get_customers()

# TODO: GET /runs/{date}
# TODO: GET /customers/{id}/usage?date=YYYY-MM-DD
# TODO: the dashboard (served from here or as its own service, your choice)
