"""Load profiles. Pick one with LOAD_PROFILE=smoke|load|stress|spike|soak|breakpoint."""
from __future__ import annotations

from locust import LoadTestShape


class StagesShape(LoadTestShape):
    """Stages are (end_second, users, spawn_rate); the run stops after the last stage."""
    stages: list[tuple[int, int, float]] = []

    def tick(self):
        t = self.get_run_time()
        for end, users, rate in self.stages:
            if t < end:
                return users, rate
        return None


class Smoke(StagesShape):
    """Does the scenario work at all under concurrency? Runs in CI on every push."""
    stages = [(30, 5, 5)]


class Load(StagesShape):
    """Expected peak traffic: ramp to 50 users, hold, ramp down."""
    stages = [(30, 50, 2), (150, 50, 2), (170, 0, 5)]


class Stress(StagesShape):
    """Step up until the SLA breaks to find the capacity limit."""
    stages = [(45, 50, 5), (90, 100, 5), (135, 150, 5), (180, 200, 5), (195, 0, 20)]


class Spike(StagesShape):
    """Sudden burst (e.g. a promo e-mail goes out) and recovery afterwards."""
    stages = [(30, 10, 5), (60, 150, 140), (90, 10, 50), (100, 0, 10)]


class Soak(StagesShape):
    """Normal load for a long time: finds leaks and slow degradation (watch server memory)."""
    stages = [(1800, 50, 2), (1810, 0, 10)]


class Breakpoint(StagesShape):
    """Keep adding users until the system breaks. Expected to FAIL the SLA - the point is
    to read in the history CSV at which load p95 / errors cross the limits."""
    stages = [(30, 200, 20), (60, 400, 20), (90, 600, 20), (120, 800, 20), (150, 1000, 20), (160, 0, 100)]


PROFILES = {"smoke": Smoke, "load": Load, "stress": Stress, "spike": Spike, "soak": Soak, "breakpoint": Breakpoint}
