"""The interactive launcher must work from the URL printed by the server."""
import pytest

from app.main import create_app

pytestmark = pytest.mark.integration


@pytest.fixture
def demo_app(tmp_path):
    instance = create_app(test_api=True, db_path=tmp_path / "demo.sqlite")
    yield instance
    instance.extensions["store"].close()


@pytest.mark.parametrize("identity", ["missing", "unknown", "expired"])
def test_root_bootstraps_an_unusable_demo_identity(demo_app, identity):
    client = demo_app.test_client()
    previous_sid = None
    if identity == "unknown":
        previous_sid = "unknown-demo-identity"
        client.set_cookie("sid", previous_sid)
    elif identity == "expired":
        client.get("/demo")
        previous_sid = client.get_cookie("sid").value
        store = demo_app.extensions["store"]
        after_retention = store.clock() + 8 * 86400
        store.clock = lambda: after_retention

    response = client.get("/", follow_redirects=True)

    assert response.status_code == 200
    assert response.request.path == "/seminars/sem-1"
    assert [r.location for r in response.history] == ["/demo", "/seminars/sem-1"]
    sid = client.get_cookie("sid").value
    assert sid != previous_sid
    assert demo_app.extensions["store"].get(sid) is not None


def test_root_preserves_an_existing_demo_identity_and_state(demo_app):
    client = demo_app.test_client()
    client.get("/demo")
    sid = client.get_cookie("sid").value
    assert client.post("/api/wishlist", json={"item_id": "sem-1"}).status_code == 201
    before = client.get("/__test__/state").json

    response = client.get("/", follow_redirects=True)

    assert response.status_code == 200
    assert response.request.path == "/catalog/in-person"
    assert client.get_cookie("sid").value == sid
    assert client.get("/__test__/state").json == before


def test_ordinary_app_does_not_bootstrap_anonymous_visitors(tmp_path):
    instance = create_app(test_api=False, db_path=tmp_path / "ordinary.sqlite")
    try:
        client = instance.test_client()
        assert client.get("/", follow_redirects=True).status_code == 401
        assert client.get("/demo").status_code == 404
        assert client.get_cookie("sid") is None
    finally:
        instance.extensions["store"].close()
