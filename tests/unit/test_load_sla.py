"""Synthetic QA lab scenarios with independent expected outcomes."""
import pytest

from load.sla import Record, evaluate

pytestmark = pytest.mark.unit


def rec(name="/seminars/[id]", method="GET", requests=100, failures=0, p95=120):
    return Record(method=method, name=name, requests=requests, failures=failures, p95_ms=p95)


def test_healthy_run_meets_sla():
    assert evaluate([rec(), rec("/api/checkout", "POST", p95=80)]) == []


@pytest.mark.parametrize("failures, broken", [(0, False), (1, False), (2, True)])
def test_error_rate_threshold_is_one_percent(failures, broken):
    # 199 requests in total; 2 failures = 1.005 % -> broken
    records = [rec(requests=100, failures=failures), rec("/catalog/online", requests=99)]
    assert bool(evaluate(records)) is broken


@pytest.mark.parametrize(
    "method, p95, broken",
    [("GET", 500, False), ("GET", 501, True), ("POST", 300, False), ("POST", 301, True)],
)
def test_p95_limits_by_method(method, p95, broken):
    assert bool(evaluate([rec(method=method, p95=p95)])) is broken


def test_too_few_samples_are_explicitly_inconclusive():
    assert "19/20 samples" in evaluate([rec(requests=19, p95=5_000), rec("/catalog/online")])[0]


def test_setup_failure_fails_gate_even_when_measured_requests_pass():
    seed = rec("[setup] seed session", "POST", requests=50, failures=50, p95=9_000)
    assert evaluate([seed, rec()]) == ["scenario preparation failed"]


def test_run_without_measured_requests_fails():
    assert evaluate([]) == ["no requests were measured"]


def test_smoke_does_not_claim_latency_slo():
    from load.sla import assess
    assert assess([rec(requests=1, p95=5000)], latency=False, smoke=True).status == "passed"
    assert assess([rec(requests=1, p95=5000)]).status == "insufficient_data"


def test_missing_required_endpoint_is_inconclusive():
    from load.sla import assess
    result = assess([rec()], required={("POST", "/api/checkout")})
    assert result.exit_code == 2
    assert result.insufficient == ["missing endpoint: POST /api/checkout"]
