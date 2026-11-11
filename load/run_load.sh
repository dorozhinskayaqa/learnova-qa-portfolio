#!/usr/bin/env bash
# Usage: load/run_load.sh [smoke|load|stress|spike|soak|breakpoint] [host]
# Runs one load profile headless and writes HTML + CSV reports to reports/<profile>/.
# Exit code 0 = gate passed, 1 = gate failed or insufficient samples (see load/sla.py).
set -euo pipefail
cd "$(dirname "$0")/.."
PROFILE="${1:-smoke}"
HOST="${2:-http://127.0.0.1:5005}"
mkdir -p "reports/${PROFILE}"
LOAD_REPORT_DIR="reports/$PROFILE" LOAD_PROFILE="$PROFILE" exec locust -f load/locustfile.py --headless --only-summary \
  --host "$HOST" --stop-timeout 10 \
  --html "reports/${PROFILE}/report.html" --csv "reports/${PROFILE}/stats"
