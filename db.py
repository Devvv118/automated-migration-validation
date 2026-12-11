"""SQLite helpers for the mock 'cloud' database."""
import os
import sqlite3
from contextlib import contextmanager

DB_PATH = os.environ.get("CUSTOMERS_DB", "cloud.db")

COLUMNS = [
    "customer_id",
    "name",
    "email",
    "plan_tier",
    "max_channels",
    "region",
    "is_active",
    "created_at",
]

SCHEMA = """
CREATE TABLE IF NOT EXISTS customers (
    customer_id  TEXT PRIMARY KEY,
    name         TEXT NOT NULL,
    email        TEXT NOT NULL,
    plan_tier    TEXT NOT NULL,
    max_channels INTEGER NOT NULL,
    region       TEXT NOT NULL,
    is_active    INTEGER NOT NULL,
    created_at   TEXT NOT NULL
)
"""


@contextmanager
def session(db_path=None):
    """Open a connection (creating the table if needed) and always close it."""
    conn = sqlite3.connect(db_path or DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute(SCHEMA)
        yield conn
    finally:
        conn.close()


def upsert_customer(conn, record):
    """Insert a customer, or update it if the customer_id already exists."""
    values = dict(record)
    values["is_active"] = int(values["is_active"])

    cols = ", ".join(COLUMNS)
    placeholders = ", ".join(f":{c}" for c in COLUMNS)
    updates = ", ".join(f"{c} = excluded.{c}" for c in COLUMNS if c != "customer_id")
    sql = (
        f"INSERT INTO customers ({cols}) VALUES ({placeholders}) "
        f"ON CONFLICT(customer_id) DO UPDATE SET {updates}"
    )
    conn.execute(sql, values)
    conn.commit()


def get_customer(conn, customer_id):
    row = conn.execute(
        "SELECT * FROM customers WHERE customer_id = ?", (customer_id,)
    ).fetchone()
    return dict(row) if row else None
