"""Load test for the Learnova demo app.

    LOAD_PROFILE=smoke locust -f load/locustfile.py --headless --host http://127.0.0.1:5005

Two user types follow a simple workload model: 80 % visitors who browse,
20 % members who buy and register. Every response is checked for content, so a
fast error page does not count as a success. When the run ends, the SLA in
load/sla.py is evaluated, and the process exits with code 1 if it is broken (CI gate).
"""
from __future__ import annotations

import logging
import json
from dataclasses import asdict
from pathlib import Path
import os
import random

from locust import HttpUser, between, events, task
from locust.exception import StopUser

from load import data
from load.sla import Record, assess, REQUIRED
from load.shapes import PROFILES

_profile = os.getenv("LOAD_PROFILE", "")
if _profile:
    if _profile not in PROFILES:
        raise SystemExit(f"Unknown LOAD_PROFILE={_profile!r}; use one of {sorted(PROFILES)}")

    class ActiveProfile(PROFILES[_profile]):  # noqa: D101 - Locust discovers this shape
        pass


def _expect(resp, *, status: int | tuple, contains: str | None = None, json_key: str | None = None):
    if resp.status_code == 0:  # no HTTP response at all: keep the real cause in the report
        resp.failure(f"connection error: {type(resp.error).__name__}: {resp.error}")
    elif resp.status_code not in (status if isinstance(status, tuple) else (status,)):
        resp.failure(f"expected {status}, got {resp.status_code}")
    elif contains and contains not in resp.text:
        resp.failure(f"body has no {contains!r}")
    elif json_key and json_key not in resp.json():
        resp.failure(f"json has no {json_key!r}")
    else:
        resp.success()


class _SeededUser(HttpUser):
    abstract = True
    payload = staticmethod(data.visitor)

    def on_start(self):
        self.seed()

    def seed(self):
        with self.client.post("/__test__/scenario", json=self.payload(), name="[setup] seed session",
                              catch_response=True) as r:
            _expect(r, status=201, json_key="sid")
            if r.status_code != 201:
                raise StopUser()


class Visitor(_SeededUser):
    """Anonymous-ish shopper: browses catalogs and product pages."""
    weight = 8
    wait_time = between(1, 3)

    def on_start(self):
        super().on_start()
        if _profile == "smoke":
            self.in_person_catalog()
            self.seminar_pdp()
            self.online_catalog()
            self.online_pdp()
            self.add_to_wishlist()

    @task(3)
    def in_person_catalog(self):
        with self.client.get("/catalog/in-person", name="/catalog/in-person", catch_response=True) as r:
            _expect(r, status=200, contains='data-testid="product-card"')

    @task(5)
    def seminar_pdp(self):
        sid = random.choice(data.SEMINAR_IDS)
        with self.client.get(f"/seminars/{sid}", name="/seminars/[id]", catch_response=True) as r:
            _expect(r, status=200, contains='data-testid="price-block"')

    @task(2)
    def online_catalog(self):
        with self.client.get("/catalog/online", name="/catalog/online", catch_response=True) as r:
            _expect(r, status=200, contains='data-testid="product-card"')

    @task(4)
    def online_pdp(self):
        pid = random.choice(data.ONLINE_IDS)
        with self.client.get(f"/online/{pid}", name="/online/[id]", catch_response=True) as r:
            _expect(r, status=200, contains='data-testid="video-block"')

    @task(1)
    def add_to_wishlist(self):
        with self.client.post("/api/wishlist", json={"item_id": random.choice(data.SEMINAR_IDS)},
                              name="/api/wishlist", catch_response=True) as r:
            _expect(r, status=(200, 201), json_key="items")



class Member(_SeededUser):
    """Member with an unlimited Pass: registers for seminars, buys tickets, leaves leads."""
    weight = 2
    wait_time = between(2, 5)
    payload = staticmethod(data.member)

    def on_start(self):
        super().on_start()
        self.todo = random.sample(data.REGISTRABLE, k=len(data.REGISTRABLE))
        if _profile == "smoke":
            self.buy_tickets()
            self.leave_lead()
            self.watch_course()
            self.register_with_membership()

    @task(4)
    def register_with_membership(self):
        if not self.todo:  # registered everywhere -> start a fresh session
            self.on_start()
        sid = self.todo.pop()
        with self.client.get(f"/seminars/{sid}", name="/seminars/[id]", catch_response=True) as r:
            _expect(r, status=200, contains='data-testid="price-block"')
        with self.client.post(f"/api/seminars/{sid}/register", json={"option_id": None},
                              name="/api/seminars/[id]/register", catch_response=True) as r:
            _expect(r, status=201, json_key="registered")

    @task(2)
    def buy_tickets(self):
        # only paid-only seminars: buying a ticket for a registrable one would make the
        # later 'register' call a legitimate 409 and pollute the error rate
        sid = random.choice(data.PAID_ONLY)
        with self.client.post("/api/checkout", json={"item": f"seminar:{sid}", "qty": random.randint(1, 3)},
                              name="/api/checkout", catch_response=True) as r:
            _expect(r, status=201, json_key="id")

    @task(1)
    def leave_lead(self):
        with self.client.post("/api/leads", name="/api/leads", catch_response=True, json={
                "form": "waiting_list", "item_id": "sem-7", "name": "Load Tester",
                "email": f"load+{random.randint(1, 10**6)}@example.test"}) as r:
            _expect(r, status=201, json_key="form")

    @task(2)
    def watch_course(self):
        with self.client.post("/api/online/course-2/access", json={"mode": "auto"},
                              name="/api/online/[id]/access", catch_response=True) as r:
            _expect(r, status=(200, 201), json_key="access")


@events.quitting.add_listener
def _check_sla(environment, **_kwargs):
    records = [
        Record(method=e.method or "", name=e.name, requests=e.num_requests, failures=e.num_failures,
               p95_ms=e.get_response_time_percentile(0.95) or 0)
        for e in environment.stats.entries.values()
    ]
    smoke = _profile == "smoke"
    result = assess(records, required=REQUIRED, latency=not smoke, smoke=smoke)
    output = Path(os.getenv("LOAD_REPORT_DIR", f"reports/{_profile or 'manual'}"))
    output.mkdir(parents=True, exist_ok=True)
    (output / "gate.json").write_text(json.dumps({
        "profile": _profile, "gate": "functional_smoke" if smoke else "demo_slo",
        "assessment": asdict(result), "records": [asdict(r) for r in records],
    }, indent=2))
    log = logging.getLogger("slo")
    log.log(logging.INFO if result.exit_code == 0 else logging.ERROR,
            "%s: %s; violations=%s; insufficient=%s", "functional smoke" if smoke else "demo SLO",
            result.status, result.violations, result.insufficient)
    environment.process_exit_code = result.exit_code
