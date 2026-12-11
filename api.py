"""Tiny FastAPI app standing in for the 'cloud' customer service.

Run with:
    uvicorn api:app --port 8000
"""
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

import db


class Customer(BaseModel):
    customer_id: str
    name: str
    email: str
    plan_tier: str
    max_channels: int
    region: str
    is_active: bool
    created_at: str


def create_app(db_path=None):
    path = db_path or db.DB_PATH
    app = FastAPI(title="Mock Cloud Customer Service")

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.post("/customers", status_code=201)
    def create_customer(customer: Customer):
        with db.session(path) as conn:
            db.upsert_customer(conn, customer.model_dump())
        return {"customer_id": customer.customer_id, "status": "stored"}

    @app.get("/customers/{customer_id}")
    def read_customer(customer_id: str):
        with db.session(path) as conn:
            row = db.get_customer(conn, customer_id)
        if row is None:
            raise HTTPException(status_code=404, detail="customer not found")
        return row

    return app


app = create_app()
