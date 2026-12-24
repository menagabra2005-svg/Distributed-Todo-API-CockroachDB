# Setup, verification and live demonstration

## Prerequisites
- Docker Desktop / Docker Engine with Compose plugin
- Python 3.11 only if running tests locally
- curl

## 1. Start the distributed database
From the repository root:
```bash
docker compose up -d
docker compose ps
docker compose logs init-cluster
```
Wait until all three CockroachDB nodes are healthy and the `app` container is running. Open:
- API documentation: http://localhost:8000/docs
- CockroachDB DB Console: http://localhost:8080
- HAProxy stats: http://localhost:8404

Check cluster membership:
```bash
sh scripts/cluster_status.sh
```
Expected: three nodes listed as members of the same cluster.

## 2. Verify the API and idempotency
```bash
curl -i http://localhost:8000/health
curl -i -X POST http://localhost:8000/tasks \
  -H 'Content-Type: application/json' \
  -H 'Idempotency-Key: demo-001' \
  -d '{"title":"Distributed DB demo","description":"created once"}'
curl -i -X POST http://localhost:8000/tasks \
  -H 'Content-Type: application/json' \
  -H 'Idempotency-Key: demo-001' \
  -d '{"title":"Distributed DB demo","description":"created once"}'
curl -sS http://localhost:8000/tasks
```
The two POST calls using the same key must return the same task UUID. Verify that only one task exists for that request.

## 3. Demonstrate concurrent inserts / load test
```bash
docker compose --profile loadtest up -d locust
```
Open http://localhost:8089. Suggested demo settings: 30 users, spawn rate 5 users/second, run for 60 seconds. Capture the Locust Statistics and Charts tabs. Stop with:
```bash
docker compose --profile loadtest stop locust
```
Record request count, failure count, median and 95th percentile latency in the report.

## 4. Demonstrate node failure and recovery
Run:
```bash
sh scripts/node_failure_demo.sh
```
The script stops node2, probes the API while the cluster is operating with the remaining nodes, then restarts node2. Capture terminal output and CockroachDB node status before/after. A three-node CockroachDB cluster can generally tolerate one node loss for replicated ranges when quorum remains available; the actual result depends on cluster health and replication state.

## 5. Run automated tests
With the cluster running:
```bash
python -m pip install -r requirements.txt
pytest -q
```

## 6. Stop the environment
```bash
docker compose down
```
To delete local database data too (irreversible):
```bash
docker compose down -v
```

## Submission checklist
- [ ] Replace team-member placeholders in `report/REPORT.md` and PDF.
- [ ] Run cluster and verify 3 nodes.
- [ ] Capture ERD (provided in `ERD.md`), API, idempotency, load test and node-failure evidence.
- [ ] Fill actual test measurements in the report; never invent results.
- [ ] Add repository URL and team information to the report.
- [ ] Push all project files to GitHub and submit the repository URL plus PDF report.
