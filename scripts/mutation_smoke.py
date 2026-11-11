"""Check three representative regressions in temporary copies, not the working tree.

This is a small sensitivity experiment, not a whole-project mutation score.
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MUTANTS = [
    ("numeric-zero-filter", "app/domain/seminar.py",
     'a.get("value") is not False and a.get("value") is not None',
     'a.get("value") not in (False, None)',
     "tests/unit/test_attributes_and_credits.py::test_tariff_attribute_filter_distinguishes_zero_from_boolean"),
    ("duplicate-credit-charge", "app/main.py",
     'if online.in_access(product, user):', 'if False and online.in_access(product, user):',
     "tests/api/test_resilience.py::test_repeated_credit_request_is_idempotent"),
    ("trial-never-expires", "app/domain/online.py",
     'if parse_dt(end) <= now:', 'if False:',
     "tests/api/test_resilience.py::test_free_trial_boundary_uses_server_clock"),
]


def run(directory, test):
    return subprocess.run([sys.executable, "-m", "pytest", test, "-q"], cwd=directory, text=True,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=30)


def main():
    results = []
    for name, file, before, after, test in MUTANTS:
        baseline = run(ROOT, test)
        if baseline.returncode != 0:
            raise RuntimeError(f"baseline failed for {name}: {baseline.stdout[-1000:]}")
        with tempfile.TemporaryDirectory(prefix="learnova-mutation-") as directory:
            copy = Path(directory) / "repo"
            shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns(".git", ".runtime", "reports", "evidence", "__pycache__", ".pytest_cache", "test-results", ".venv"))
            path = copy / file
            source = path.read_text()
            if source.count(before) != 1:
                raise RuntimeError(f"mutation target is ambiguous: {name}")
            mutated = source.replace(before, after)
            compile(mutated, file, "exec")
            path.write_text(mutated)
            result = run(copy, test)
            detected = result.returncode == 1 and " failed" in result.stdout and "ERROR " not in result.stdout
            results.append({"mutant": name, "test": test, "baseline_exit": 0,
                            "mutant_exit": result.returncode, "detected": detected,
                            "summary": result.stdout.strip().splitlines()[-1]})
    output = ROOT / "reports/mutation-smoke.json"
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps({"scope": "three selected regressions; no global mutation score", "results": results}, indent=2) + "\n")
    print(json.dumps(results, indent=2))
    return 0 if all(r["detected"] for r in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
