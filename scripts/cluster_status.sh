#!/bin/sh
set -eu
docker compose exec node1 cockroach node status --insecure --host=node1:26257
