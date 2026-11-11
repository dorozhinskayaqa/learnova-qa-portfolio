"""Synthetic QA lab scenarios with independent expected outcomes."""
import sqlite3
from contextlib import closing

import pytest

from app.main import create_app
from app.store import Store
from tests.support.cases import seminar_case

pytestmark = pytest.mark.integration


@pytest.fixture
def app(tmp_path):
    instance = create_app(test_api=True, db_path=tmp_path / "learnova.sqlite")
    yield instance
    instance.extensions["store"].close()


def seeded_client(app, case='ticket_only'):
    client = app.test_client()
    sid = client.post("/__test__/scenario", json=seminar_case(case).to_json()).json["sid"]
    return client, sid


def test_order_and_tickets_are_committed_together_and_survive_reopen(app, tmp_path):
    client, sid = seeded_client(app)
    order = client.post("/api/checkout", json={"item": "seminar:sem-1", "qty": 3}).json
    with closing(app.extensions["store"].connect()) as conn:
        row = conn.execute("SELECT o.qty AS ordered,t.qty AS granted FROM orders o JOIN tickets t ON t.sid=o.sid AND t.item=substr(o.item,9) WHERE o.sid=?", (sid,)).fetchone()
        assert tuple(row) == (3, 3)
    reopened = create_app(test_api=True, db_path=tmp_path / "learnova.sqlite")
    other = reopened.test_client()
    other.set_cookie("sid", sid)
    assert other.get("/__test__/state").json["orders"] == [order]
    reopened.extensions["store"].close()


def test_database_write_failure_rolls_back_entire_registration(app):
    client, sid = seeded_client(app, 'member_eligible')
    before = client.get("/__test__/state").json
    with closing(app.extensions["store"].connect()) as conn, conn:
        conn.execute("CREATE TRIGGER reject_delivery BEFORE INSERT ON outbox BEGIN SELECT RAISE(ABORT, 'controlled test failure'); END")
    response = client.post("/api/seminars/sem-1/register", json={})
    assert response.status_code == 500
    assert response.json == {"error": "internal server error"}
    assert client.get("/__test__/state").json == before
    with closing(app.extensions["store"].connect()) as conn:
        assert conn.execute("SELECT COUNT(*) FROM tickets WHERE sid=?", (sid,)).fetchone()[0] == 0
        assert conn.execute("SELECT COUNT(*) FROM grants WHERE sid=?", (sid,)).fetchone()[0] == 0
        assert conn.execute("SELECT json_extract(payload,'$.user.subscription.balance') FROM sessions WHERE sid=?", (sid,)).fetchone()[0] == 5


def test_foreign_keys_and_quantity_constraints_protect_ledger(app):
    _, sid = seeded_client(app)
    with closing(app.extensions["store"].connect()) as conn:
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO tickets VALUES(?,?,?)", ("missing-session", "sem-1", 1))
        conn.rollback()
        with pytest.raises(sqlite3.IntegrityError):
            conn.execute("INSERT INTO tickets VALUES(?,?,?)", (sid, "sem-1", -1))


def test_read_only_request_does_not_rewrite_session_or_ledger(app):
    client, _ = seeded_client(app, 'enrolled_member_only')
    before = client.get("/__test__/state").json
    with closing(app.extensions["store"].connect()) as conn, conn:
        conn.execute("CREATE TRIGGER reject_read_rewrite BEFORE UPDATE ON sessions BEGIN SELECT RAISE(ABORT, 'read unexpectedly wrote'); END")
    assert client.get("/api/wishlist").status_code == 200
    response = client.get("/__test__/state")
    assert response.status_code == 200
    assert response.json == before


def test_separate_app_instances_share_sqlite_atomicity(app, tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    from threading import Barrier

    _, sid = seeded_client(app, 'member_eligible')
    second = create_app(test_api=True, db_path=tmp_path / "learnova.sqlite")
    barrier = Barrier(2)

    def register(instance):
        client = instance.test_client()
        client.set_cookie("sid", sid)
        barrier.wait(timeout=5)
        return client.post("/api/seminars/sem-1/register", json={}).status_code

    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            assert sorted(pool.map(register, [app, second])) == [201, 409]
        with closing(app.extensions["store"].connect()) as conn:
            assert conn.execute("SELECT qty FROM tickets WHERE sid=?", (sid,)).fetchone()[0] == 1
            assert conn.execute("SELECT COUNT(*) FROM outbox WHERE sid=?", (sid,)).fetchone()[0] == 2
    finally:
        second.extensions["store"].close()


def test_session_retention_is_bounded_and_eviction_cascades():
    clock = [1000]
    store = Store(ttl=100, max_sessions=2, clock=lambda: clock[0])
    try:
        a = store.create(seminar_case('enrolled_member_only').to_json())
        clock[0] += 1
        b = store.create(seminar_case('ticket_only').to_json())
        clock[0] += 1
        c = store.create(seminar_case('ticket_only').to_json())
        assert store.get(a) is None
        assert store.get(b) is not None and store.get(c) is not None
        with closing(store.connect()) as conn:
            assert conn.execute("SELECT COUNT(*) FROM tickets WHERE sid=?", (a,)).fetchone()[0] == 0
        clock[0] += 101
        assert store.get(c) is None
        store.create(seminar_case('ticket_only').to_json())
        with closing(store.connect()) as conn:
            assert conn.execute("SELECT COUNT(*) FROM sessions").fetchone()[0] == 1
    finally:
        store.close()


@pytest.mark.parametrize("setting", [None, "0", "1"])
def test_test_api_requires_explicit_opt_in(monkeypatch, setting):
    if setting is None:
        monkeypatch.delenv("LEARNOVA_TEST_API", raising=False)
    else:
        monkeypatch.setenv("LEARNOVA_TEST_API", setting)
    instance = create_app()
    client = instance.test_client()
    assert client.post("/__test__/scenario", json={}).status_code == (201 if setting == "1" else 404)
    assert client.get("/demo").status_code == (302 if setting == "1" else 404)
    instance.extensions["store"].close()
