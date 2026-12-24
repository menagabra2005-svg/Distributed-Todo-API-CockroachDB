import os
import time
import random
from pathlib import Path
import psycopg
from psycopg.rows import dict_row

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://root@localhost:26257/defaultdb?sslmode=disable"
)

def connect():
    return psycopg.connect(DATABASE_URL, row_factory=dict_row, connect_timeout=5)

def initialize_database():
    schema = Path(__file__).with_name("schema.sql").read_text()
    last_error = None
    for attempt in range(30):
        try:
            with connect() as conn:
                conn.execute(schema)
            return
        except Exception as exc:
            last_error = exc
            time.sleep(min(2, 0.5 + attempt * 0.1))
    raise RuntimeError(f"Database initialization failed: {last_error}")

def run_transaction(operation, max_retries=8):
    """Retry CockroachDB serialization errors (40001) with bounded backoff."""
    for attempt in range(max_retries):
        try:
            with connect() as conn:
                with conn.transaction():
                    return operation(conn)
        except psycopg.Error as exc:
            if getattr(exc, "sqlstate", None) != "40001" or attempt == max_retries - 1:
                raise
            time.sleep(min(0.5, (0.01 * (2 ** attempt)) + random.uniform(0, 0.02)))
    raise RuntimeError("Transaction retry limit reached")
