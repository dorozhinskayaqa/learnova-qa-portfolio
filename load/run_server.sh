#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export LEARNOVA_TEST_API=1
export LEARNOVA_DB="${LEARNOVA_DB:-.runtime/load.sqlite}"
mkdir -p .runtime
exec gunicorn --no-control-socket --workers 1 --threads "${THREADS:-16}" --bind "${BIND:-127.0.0.1:5005}" \
  --keep-alive "${KEEP_ALIVE:-5}" --log-level warning "app.main:create_app()"
