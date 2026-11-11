"""Synthetic QA lab scenarios with independent expected outcomes."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from threading import Barrier

import pytest
import requests

from tests.support.builders import option, subscription
from tests.support.cases import online_case, seminar_case

pytestmark = pytest.mark.api


def test_repeated_credit_request_is_idempotent(seeded):
    sc, pid = online_case('credit_offer')
    client = seeded(sc)
    first, second = client.online_access(pid, "credits"), client.online_access(pid, "credits")
    assert (first.status_code, second.status_code) == (201, 200)
    state = client.state()
    assert state["user"]["subscription"]["balance"] == 3
    assert state["grants"] == [{"item": pid, "grant_access": "subscription"}]


@pytest.mark.parametrize("balance,status,left", [(1, 403, 1), (2, 201, 0), (3, 201, 1)])
def test_credit_boundary_matches_missing_lesson_count(seeded, balance, status, left):
    sc, pid = online_case('credit_offer')
    sc.user["subscription"] = subscription(balance=balance)
    client = seeded(sc)
    before = client.state()
    assert client.online_access(pid, "credits").status_code == status
    state = client.state()
    assert state["user"]["subscription"]["balance"] == left
    if status == 403:
        assert state == before


def test_owned_lesson_is_not_charged_again_with_course(seeded):
    sc, pid = online_case('credit_offer')
    sc.user["access"] = ["lesson-1"]
    client = seeded(sc)
    assert client.online_access(pid, "credits").json()["balance"] == 4


@pytest.mark.parametrize("platform,expired_case", [("site", 'trial_ended_web'), ("app", 'trial_ended_app')])
@pytest.mark.parametrize("elapsed,expired", [(172799, False), (172800, True), (172801, True)])
def test_free_trial_boundary_uses_server_clock(seeded, platform, expired_case, elapsed, expired):
    sc, pid = online_case('trial_offer_web')
    sc.platform, sc.now = platform, "2027-01-01T00:00:00+00:00"
    client = seeded(sc)
    assert client.online_access(pid, "trial_48h").status_code == 201
    instant = datetime(2027, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=elapsed)
    r = client.http.post(f"{client.base_url}/__test__/clock", json={"now": instant.isoformat()}, timeout=10)
    assert r.status_code == 200
    state = client.state()
    assert (pid not in state["user"]["access"]) is expired
    html = client.http.get(f"{client.base_url}/online/{pid}", timeout=10).text
    assert f'data-case="{expired_case if expired else ('owned_series_upgrade' if platform == "site" else 'owned_series_app')}"' in html
    if expired:
        assert client.online_access(pid, "trial_48h").status_code == 403


@pytest.mark.parametrize("qty", [0, -1, 11, "abc", None, True, False, 1.5, "2", [], {}])
def test_invalid_ticket_quantity_changes_nothing(seeded, qty):
    client = seeded(seminar_case('ticket_only'))
    before = client.state()
    response = client.checkout("seminar:sem-1", qty=qty)
    assert response.status_code == 422
    assert "qty" in response.json()["error"]
    assert client.state() == before


@pytest.mark.parametrize("qty", [1, 10])
def test_ticket_quantity_is_consistent_in_order_and_access(seeded, qty):
    client = seeded(seminar_case('ticket_only'))
    response = client.checkout("seminar:sem-1", qty=qty)
    assert response.status_code == 201
    order = response.json()
    state = client.state()
    assert order["qty"] == state["user"]["seminar_tickets"]["sem-1"] == qty
    assert order["total_eur"] == 500 * qty
    assert state["orders"] == [order]


@pytest.mark.parametrize("item,status", [("tariff:ghost", 422), ("seminar:sem-1", 403)])
def test_unavailable_checkout_item_changes_nothing(seeded, item, status):
    client = seeded(seminar_case('plan_offer'))
    before = client.state()
    assert client.checkout(item).status_code == status
    assert client.state() == before


@pytest.mark.parametrize("opt,status", [("plus", 403), ("inactive", 422), ("ghost", 422)])
def test_membership_only_covers_included_option(seeded, opt, status):
    client = seeded(seminar_case('member_eligible', seminar_overrides={"options": [
        option("core"), option("plus"), option("inactive", status="inactive")]}))
    before = client.state()
    assert client.register("sem-1", opt).status_code == status
    assert client.state() == before


@pytest.mark.parametrize("opt", ["inactive", "ghost", [], 123])
def test_checkout_rejects_invalid_option_without_order(seeded, opt):
    client = seeded(seminar_case('ticket_only', seminar_overrides={"options": [option("core"), option("inactive", status="inactive")]}))
    before = client.state()
    assert client.checkout("seminar:sem-1", option=opt).status_code == 422
    assert client.state() == before


def test_checkout_key_replay_preserves_order_and_changed_payload_conflicts(seeded):
    client = seeded(seminar_case('ticket_only'))
    url = f"{client.base_url}/api/checkout"
    headers = {"Idempotency-Key": "retry-after-lost-response"}
    body = {"item": "seminar:sem-1", "qty": 2}
    first = client.http.post(url, json=body, headers=headers, timeout=10)
    replay = client.http.post(url, json=body, headers=headers, timeout=10)
    conflict = client.http.post(url, json={**body, "qty": 3}, headers=headers, timeout=10)
    assert (first.status_code, replay.status_code, conflict.status_code) == (201, 200, 409)
    assert first.json() == replay.json()
    assert client.state()["orders"] == [first.json()]
    assert client.state()["user"]["seminar_tickets"] == {"sem-1": 2}


def parallel_posts(client, endpoint, body, headers=None):
    barrier = Barrier(2)

    def post(_):
        barrier.wait(timeout=5)
        return requests.post(f"{client.base_url}{endpoint}", json=body, headers=headers,
                             cookies={"sid": client.sid}, timeout=10)

    with ThreadPoolExecutor(max_workers=2) as pool:
        return list(pool.map(post, range(2)))


def test_concurrent_registration_has_one_charge_and_one_set_of_side_effects(seeded):
    client = seeded(seminar_case('member_eligible', user_overrides={"subscription": subscription(balance=1)}))
    responses = parallel_posts(client, "/api/seminars/sem-1/register", {})
    assert sorted(r.status_code for r in responses) == [201, 409]
    state = client.state()
    assert state["user"]["subscription"]["balance"] == 0
    assert state["user"]["seminar_tickets"] == {"sem-1": 1}
    assert len(state["grants"]) == len(state["outbox"]["crm"]) == len(state["outbox"]["email"]) == 1


def test_concurrent_credit_requests_charge_once(seeded):
    sc, pid = online_case('credit_offer')
    client = seeded(sc)
    responses = parallel_posts(client, f"/api/online/{pid}/access", {"mode": "credits"})
    assert sorted(r.status_code for r in responses) == [200, 201]
    assert client.state()["user"]["subscription"]["balance"] == 3
    assert len(client.state()["grants"]) == 1


def test_concurrent_checkout_replay_commits_one_order(seeded):
    client = seeded(seminar_case('ticket_only'))
    responses = parallel_posts(client, "/api/checkout", {"item": "seminar:sem-1", "qty": 2}, {"Idempotency-Key": "concurrent-pay"})
    assert sorted(r.status_code for r in responses) == [200, 201]
    assert responses[0].json()["id"] == responses[1].json()["id"]
    assert len(client.state()["orders"]) == 1


def test_sessions_are_isolated_even_with_identical_catalog_ids(seeded):
    a, b = seeded(seminar_case('member_eligible')), seeded(seminar_case('member_eligible'))
    before_b = b.state()
    assert a.register("sem-1").status_code == 201
    assert b.state() == before_b
    assert a.state()["user"]["subscription"]["balance"] == 4


def test_free_member_session_preserves_context_without_unlocking_siblings(seeded):
    sc, _ = online_case('included_free_session')
    sc.online[0]["access_modes"] = ["subscription"]
    sc.online[2]["access_modes"] = ["subscription"]
    client = seeded(sc)
    response = client.http.get(client.base_url + "/online/lesson-1?from=course", timeout=10)
    assert response.status_code == 200
    assert response.url.endswith("/online/course-1?lesson=lesson-1&autoplay=1")
    state = client.state()
    assert state["user"]["access"] == ["lesson-1"]
    assert state["user"]["subscription"]["balance"] == 3
    assert state["grants"] == [{"item": "lesson-1", "grant_access": "subscription"}]


def test_free_lesson_trial_does_not_grant_parent_course(seeded):
    sc, _ = online_case('trial_offer_web')
    client = seeded(sc)
    assert client.online_access("lesson-1", "trial_48h").status_code == 201
    state = client.state()
    assert state["user"]["access"] == ["lesson-1"]
    assert set(state["user"]["access_expires"]) == {"lesson-1"}


def test_unlimited_lesson_play_grants_once_without_charging(seeded):
    sc, pid = online_case('unlimited_session')
    client = seeded(sc)
    for _ in range(2):
        response = client.http.get(client.base_url + f"/online/{pid}?autoplay=1", timeout=10)
        assert response.status_code == 200
        assert 'data-state="playing"' in response.text
    state = client.state()
    assert state["user"]["subscription"]["balance"] == "unlimited"
    assert state["grants"] == [{"item": pid, "grant_access": "subscription"}]


def test_autoplay_parameter_alone_does_not_grant_or_play_locked_lesson(seeded):
    sc, _ = online_case('web_upgrade')
    client = seeded(sc)
    before = client.state()
    response = client.http.get(client.base_url + "/online/lesson-1?autoplay=1", timeout=10)
    assert response.status_code == 200
    assert 'data-state="playing"' not in response.text
    assert client.state() == before


@pytest.mark.parametrize("status", ["active", "renewal_window"])
def test_membership_supersedes_expired_free_invitation(seeded, status):
    sc, pid = online_case('trial_ended_web')
    sc.user["subscription"] = subscription(status=status)
    client = seeded(sc)
    html = client.http.get(client.base_url + f"/online/{pid}", timeout=10).text
    assert 'data-case="included_free_series"' in html
    assert client.online_access(pid, "auto").status_code == 201


@pytest.mark.parametrize("endpoint,payload", [
    ("/api/checkout", {"item": "seminar:sem-1"}), ("/api/online/course-1/access", {"mode": "credits"}),
    ("/api/wishlist", {"item_id": "sem-1"}), ("/api/leads", {}), ("/api/seminars/sem-1/register", {})])
def test_write_endpoints_require_session(base_url, endpoint, payload):
    assert requests.post(base_url + endpoint, json=payload, timeout=10).status_code == 401


@pytest.mark.parametrize("payload", [[], 1, "text", None])
def test_non_object_json_is_rejected_without_side_effects(seeded, payload):
    client = seeded(seminar_case('ticket_only'))
    before = client.state()
    assert client.http.post(client.base_url + "/api/checkout", json=payload, timeout=10).status_code == 422
    assert client.state() == before
