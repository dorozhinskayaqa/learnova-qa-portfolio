"""Demonstration SLO policy. Missing samples are not a latency pass."""
from dataclasses import dataclass, field

SETUP_PREFIX = "[setup]"
MAX_ERROR_RATE = 0.01
P95_MS = {"GET": 500, "POST": 300, "DELETE": 300}
MIN_REQUESTS_FOR_P95 = 20
REQUIRED = {
    ("GET", "/seminars/[id]"), ("GET", "/online/[id]"),
    ("GET", "/catalog/in-person"), ("GET", "/catalog/online"),
    ("POST", "/api/wishlist"), ("POST", "/api/checkout"),
    ("POST", "/api/leads"), ("POST", "/api/online/[id]/access"),
    ("POST", "/api/seminars/[id]/register"),
}


@dataclass(frozen=True)
class Record:
    method: str
    name: str
    requests: int
    failures: int
    p95_ms: float


@dataclass
class Assessment:
    status: str
    violations: list[str] = field(default_factory=list)
    insufficient: list[str] = field(default_factory=list)

    @property
    def exit_code(self):
        return {"passed": 0, "failed": 1, "insufficient_data": 2}[self.status]


def assess(records, *, required=(), latency=True, smoke=False):
    measured = [r for r in records if not r.name.startswith(SETUP_PREFIX)]
    violations, insufficient = [], []
    if any(r.failures for r in records if r.name.startswith(SETUP_PREFIX)):
        violations.append("scenario preparation failed")
    total, failed = sum(r.requests for r in measured), sum(r.failures for r in measured)
    if total == 0:
        violations.append("no requests were measured")
    elif (failed > 0 if smoke else failed / total >= MAX_ERROR_RATE):
        violations.append(f"error rate {failed / total:.2%} ({failed}/{total})")
    observed = {(r.method, r.name) for r in measured if r.requests > 0}
    for method, name in sorted(set(required) - observed):
        insufficient.append(f"missing endpoint: {method} {name}")
    if latency:
        for r in measured:
            limit = P95_MS.get(r.method)
            if not limit:
                continue
            if r.requests < MIN_REQUESTS_FOR_P95:
                insufficient.append(f"{r.method} {r.name}: {r.requests}/{MIN_REQUESTS_FOR_P95} samples")
            elif r.p95_ms > limit:
                violations.append(f"{r.method} {r.name}: p95 {r.p95_ms:.0f} ms > {limit} ms")
    return Assessment("failed" if violations else "insufficient_data" if insufficient else "passed", violations, insufficient)


def evaluate(records):
    """Compatibility helper for small policy tests; includes insufficient data."""
    result = assess(records)
    return result.violations + result.insufficient
