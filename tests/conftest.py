"""Synthetic QA lab scenarios with independent expected outcomes."""
from __future__ import annotations

import threading

import pytest
from playwright.sync_api import Page, expect
from werkzeug.serving import make_server

from app.main import create_app
from tests.support.client import ApiClient
from tests.support.builders import Scenario

expect.set_options(timeout=5_000)


@pytest.fixture(scope="session")
def base_url(pytestconfig) -> str:
    external = pytestconfig.getoption("--base-url", default=None)
    if external:
        yield external.rstrip("/")
        return
    app = create_app(test_api=True)
    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    thread.join(timeout=5)
    app.extensions["store"].close()


@pytest.fixture
def api(base_url) -> ApiClient:
    return ApiClient(base_url)


class Seeder:
    """Callable fixture object: ``session = scenario(Scenario(...), page)``."""

    def __init__(self, base_url: str):
        self.base_url = base_url

    def __call__(self, sc: Scenario, *pages: Page) -> ApiClient:
        client = ApiClient(self.base_url)
        client.seed(sc.to_json())
        for p in pages:
            p.context.add_cookies([{"name": "sid", "value": client.sid, "url": self.base_url}])
        return client


@pytest.fixture
def scenario(base_url) -> Seeder:
    return Seeder(base_url)


@pytest.fixture
def mobile(new_context, playwright) -> Page:
    ctx = new_context(**playwright.devices["Pixel 7"])
    return ctx.new_page()
