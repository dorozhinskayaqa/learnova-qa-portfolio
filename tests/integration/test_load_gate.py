"""Synthetic QA lab scenarios with independent expected outcomes."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.integration

HOOK = r'''
from types import SimpleNamespace
from load.locustfile import _check_sla
from load.sla import REQUIRED
import os

entries = {}
for index, (method, name) in enumerate(sorted(REQUIRED)):
    count = 1 if os.environ['GATE_CASE'] == 'sparse' else 50
    entries[index] = SimpleNamespace(method=method, name=name, num_requests=count, num_failures=0,
                                    get_response_time_percentile=lambda _: 100)
if os.environ['GATE_CASE'] == 'setup_failure':
    entries['setup'] = SimpleNamespace(method='POST', name='[setup] seed session', num_requests=1,
                                      num_failures=1, get_response_time_percentile=lambda _: 100)
env = SimpleNamespace(stats=SimpleNamespace(entries=entries), process_exit_code=None)
_check_sla(env)
raise SystemExit(env.process_exit_code)
'''


@pytest.mark.parametrize("case,code,status", [("healthy", 0, "passed"), ("sparse", 2, "insufficient_data"), ("setup_failure", 1, "failed")])
def test_hook_process_exit_and_report_agree(tmp_path, case, code, status):
    root = Path(__file__).parents[2]
    env = dict(os.environ, LOAD_PROFILE="load", LOAD_REPORT_DIR=str(tmp_path), GATE_CASE=case)
    result = subprocess.run([sys.executable, "-c", HOOK], cwd=root, env=env, capture_output=True, text=True, timeout=20)
    assert result.returncode == code, result.stderr
    report = json.loads((tmp_path / "gate.json").read_text())
    assert report["assessment"]["status"] == status
