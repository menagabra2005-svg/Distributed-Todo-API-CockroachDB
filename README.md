# Distributed Todo API — CockroachDB 23.1

A small REST API backed by a **3-node CockroachDB v23.1 cluster**. It demonstrates:
- A relational schema designed for distributed SQL.
- Transaction retries for CockroachDB serialization failures (`SQLSTATE 40001`).
- Idempotent task creation using the `Idempotency-Key` request header.
- Connection recovery through HAProxy and application-level reconnect/retry.
- Concurrent-load testing and a node-failure demonstration.

> **Important before submission:** Run the commands in `docs/SETUP_AND_DEMO.md` on your machine and replace the report's execution-status placeholders with your actual screenshots/results. Do not claim a node-failure or load test passed until you have run it.

## Stack
- CockroachDB v23.1 (3 nodes, insecure local-development mode)
- Python 3.11, FastAPI, psycopg 3
- HAProxy TCP load balancing
- Locust for concurrent load tests

## Quick start
```bash
docker compose up -d
docker compose ps
docker compose logs -f app
```
API: http://localhost:8000/docs  
CockroachDB DB Console: http://localhost:8080

## API examples
Create (send a unique idempotency key):
```bash
curl -X POST http://localhost:8000/tasks \
  -H "Content-Type: application/json" \
  -H "Idempotency-Key: task-create-001" \
  -d '{"title":"Submit distributed DB project","description":"Run final tests"}'
```
List:
```bash
curl http://localhost:8000/tasks
```
Get:
```bash
curl http://localhost:8000/tasks/1
```
Update:
```bash
curl -X PATCH http://localhost:8000/tasks/1 \
  -H "Content-Type: application/json" \
  -d '{"title":"Updated title","completed":true}'
```
Delete:
```bash
curl -X DELETE http://localhost:8000/tasks/1
```

## Project structure
- `app/` — REST API, schema, database/retry logic
- `haproxy/` — TCP proxy across database nodes
- `tests/` — API and idempotency tests
- `loadtest/` — Locust concurrent workload
- `scripts/` — cluster status and node-failure demo
- `docs/` — setup, architecture, ERD and demo checklist
- `report/` — report source and generated PDF
