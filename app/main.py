from contextlib import asynccontextmanager
from typing import Optional
from uuid import UUID
from fastapi import FastAPI, HTTPException, Header
from pydantic import BaseModel, Field
from psycopg.errors import UniqueViolation
from .db import initialize_database, connect, run_transaction

@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database()
    yield

app = FastAPI(
    title="Distributed Todo API",
    description="REST API backed by a three-node CockroachDB cluster.",
    version="1.0.0",
    lifespan=lifespan
)

class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    description: Optional[str] = None

class TaskUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    description: Optional[str] = None
    completed: Optional[bool] = None

def as_task(row):
    return dict(row) if row else None

@app.get("/health")
def health():
    try:
        with connect() as conn:
            row = conn.execute("SELECT now() AS database_time, crdb_internal.node_id() AS node_id").fetchone()
        return {"status": "ok", "database_time": row["database_time"], "node_id": row["node_id"]}
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Database unavailable: {type(exc).__name__}")

@app.post("/tasks", status_code=201)
def create_task(payload: TaskCreate, idempotency_key: str = Header(..., alias="Idempotency-Key", min_length=1, max_length=120)):
    def operation(conn):
        existing = conn.execute(
            """SELECT t.* FROM idempotency_keys i JOIN tasks t ON t.id=i.task_id
               WHERE i.idempotency_key=%s""", (idempotency_key,)
        ).fetchone()
        if existing:
            return as_task(existing)
        task = conn.execute(
            "INSERT INTO tasks (title, description) VALUES (%s, %s) RETURNING *",
            (payload.title, payload.description)
        ).fetchone()
        conn.execute(
            "INSERT INTO idempotency_keys (idempotency_key, task_id) VALUES (%s, %s)",
            (idempotency_key, task["id"])
        )
        return as_task(task)
    try:
        return run_transaction(operation)
    except UniqueViolation:
        # A concurrent duplicate request may win the unique-key race.
        with connect() as conn:
            row = conn.execute(
                """SELECT t.* FROM idempotency_keys i JOIN tasks t ON t.id=i.task_id
                   WHERE i.idempotency_key=%s""", (idempotency_key,)
            ).fetchone()
        if row:
            return as_task(row)
        raise HTTPException(status_code=409, detail="Idempotency key conflict; retry request")

@app.get("/tasks")
def list_tasks(limit: int = 100, offset: int = 0):
    limit = max(1, min(limit, 500))
    with connect() as conn:
        rows = conn.execute(
            "SELECT * FROM tasks ORDER BY created_at DESC LIMIT %s OFFSET %s",
            (limit, max(0, offset))
        ).fetchall()
    return [as_task(r) for r in rows]

@app.get("/tasks/{task_id}")
def get_task(task_id: UUID):
    with connect() as conn:
        row = conn.execute("SELECT * FROM tasks WHERE id=%s", (task_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Task not found")
    return as_task(row)

@app.patch("/tasks/{task_id}")
def update_task(task_id: UUID, payload: TaskUpdate):
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=400, detail="No fields supplied")
    allowed = {"title", "description", "completed"}
    if set(changes) - allowed:
        raise HTTPException(status_code=400, detail="Invalid fields")
    assignments = ", ".join(f"{key}=%s" for key in changes)
    values = list(changes.values())
    with connect() as conn:
        row = conn.execute(
            f"UPDATE tasks SET {assignments}, updated_at=now() WHERE id=%s RETURNING *",
            (*values, task_id)
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Task not found")
    return as_task(row)

@app.delete("/tasks/{task_id}", status_code=204)
def delete_task(task_id: UUID):
    with connect() as conn:
        cur = conn.execute("DELETE FROM tasks WHERE id=%s", (task_id,))
    if cur.rowcount == 0:
        raise HTTPException(status_code=404, detail="Task not found")
    return None
