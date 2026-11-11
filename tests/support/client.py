"""Synthetic QA lab scenarios with independent expected outcomes."""
from __future__ import annotations

import requests


class ApiClient:
    def __init__(self, base_url: str):
        self.base_url = base_url
        self.http = requests.Session()
        self.sid: str | None = None

    def seed(self, scenario: dict) -> "ApiClient":
        r = self.http.post(f"{self.base_url}/__test__/scenario", json=scenario, timeout=10)
        r.raise_for_status()
        self.sid = r.json()["sid"]
        return self

    def state(self) -> dict:
        r = self.http.get(f"{self.base_url}/__test__/state", timeout=10)
        r.raise_for_status()
        return r.json()

    # -- product endpoints --------------------------------------------------
    def register(self, seminar_id: str, option_id: str | None = None) -> requests.Response:
        return self.http.post(f"{self.base_url}/api/seminars/{seminar_id}/register",
                              json={"option_id": option_id}, timeout=10)

    def add_to_wishlist(self, item_id: str) -> requests.Response:
        return self.http.post(f"{self.base_url}/api/wishlist", json={"item_id": item_id}, timeout=10)

    def wishlist(self) -> requests.Response:
        return self.http.get(f"{self.base_url}/api/wishlist", timeout=10)

    def remove_from_wishlist(self, item_id: str) -> requests.Response:
        return self.http.delete(f"{self.base_url}/api/wishlist/{item_id}", timeout=10)

    def lead(self, **payload) -> requests.Response:
        return self.http.post(f"{self.base_url}/api/leads", json=payload, timeout=10)

    def online_access(self, product_id: str, mode: str) -> requests.Response:
        return self.http.post(f"{self.base_url}/api/online/{product_id}/access", json={"mode": mode}, timeout=10)

    def checkout(self, item: str, qty: int = 1, option: str | None = None) -> requests.Response:
        return self.http.post(f"{self.base_url}/api/checkout",
                              json={"item": item, "qty": qty, "option": option}, timeout=10)
