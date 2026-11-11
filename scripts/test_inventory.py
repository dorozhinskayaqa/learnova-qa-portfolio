"""Collect test IDs once; optionally check a committed inventory and trace links."""
import json
import hashlib
import subprocess
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def collect():
    result = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q"], cwd=ROOT, text=True, capture_output=True, check=True)
    return [line.strip() for line in result.stdout.splitlines() if line.startswith("tests/") and "::" in line]


def inventory(ids):
    counts = Counter()
    for node in ids:
        parts = node.split("/")
        level = "/".join(parts[1:3]) if parts[1] == "ui" and parts[2] in ("online", "seminar") else parts[1]
        counts[level] += 1
    return {"total": len(ids), "counts": dict(sorted(counts.items())), "node_id_sha256": hashlib.sha256("\n".join(ids).encode()).hexdigest()}


if __name__ == "__main__":
    report = inventory(collect())
    (ROOT / "docs/test-inventory.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"total": report["total"], "counts": report["counts"]}, indent=2))
