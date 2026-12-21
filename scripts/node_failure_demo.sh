#!/bin/sh
# Run from project root. Keep this terminal open to observe the recovery.
set -eu
echo "Before failure:"
curl -fsS http://localhost:8000/health
echo
echo "Stopping node2 for 45 seconds..."
docker compose stop node2
sleep 5
echo "API health while node2 is stopped:"
for i in 1 2 3 4 5; do
  date
  curl -sS -w '\nHTTP %{http_code}\n' http://localhost:8000/health || true
  sleep 3
done
echo "Restarting node2..."
docker compose start node2
sleep 15
echo "After recovery:"
curl -fsS http://localhost:8000/health
echo
