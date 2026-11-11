"""Synthetic QA lab scenarios with independent expected outcomes."""
import pytest

from tests.support.builders import option, subscription
from tests.support.cases import seminar_case
from tests.support.client import ApiClient

pytestmark = pytest.mark.api


def test_register_returns_201_and_writes_off_one_seminar(seeded):
    client = seeded(seminar_case('member_eligible'))

    r = client.register("sem-1")

    assert r.status_code == 201
    assert r.json() == {"registered": True, "option_id": None, "balance": 4}
    state = client.state()
    assert state["user"]["seminar_tickets"] == {"sem-1": 1}
    assert state["outbox"]["email"][0]["to"] == "events@learnova.example"
    assert state["outbox"]["crm"][0]["type"] == "workshop_reservation"


def test_second_registration_is_rejected_and_charges_nothing(seeded):
    client = seeded(seminar_case('member_eligible'))
    client.register("sem-1")

    r = client.register("sem-1")

    assert r.status_code == 409
    assert client.state()["user"]["subscription"]["balance"] == 4


@pytest.mark.parametrize(
    "membership",
    [
        pytest.param(None, id="no-subscription"),
        pytest.param(subscription(balance=0), id="balance-0"),
        pytest.param(subscription(status="expired"), id="expired"),
        pytest.param(subscription(topics=["writing"]), id="country-not-covered"),
    ],
)
def test_not_eligible_member_gets_403(seeded, membership):
    client = seeded(seminar_case('dual_offer', user_overrides={"subscription": membership}))

    r = client.register("sem-1")

    assert r.status_code == 403
    assert client.state()["grants"] == []


def test_paid_only_seminar_cannot_be_taken_with_membership(seeded):
    client = seeded(seminar_case('ticket_only', user_overrides={"subscription": subscription()}))
    assert client.register("sem-1").status_code == 403


@pytest.mark.parametrize("case", ['archived', 'full'])
def test_archived_or_sold_out_seminar_returns_409(seeded, case):
    client = seeded(seminar_case(case, user_overrides={"subscription": subscription()}))
    assert client.register("sem-1").status_code == 409


def test_default_option_is_first_active_one(seeded):
    client = seeded(seminar_case('member_eligible', seminar_overrides={
        "options": [option("old", status="inactive"), option("core"), option("plus")]}))

    assert client.register("sem-1").json()["option_id"] == "core"


@pytest.mark.parametrize("option_id", ["old", "does-not-exist"])
def test_inactive_or_unknown_option_returns_422(seeded, option_id):
    client = seeded(seminar_case('member_eligible', seminar_overrides={
        "options": [option("old", status="inactive"), option("core"), option("plus")]}))

    r = client.register("sem-1", option_id)

    assert r.status_code == 422
    assert client.state()["user"]["subscription"]["balance"] == 5


def test_unknown_seminar_returns_404(seeded):
    assert seeded(seminar_case('member_eligible')).register("nope").status_code == 404


def test_request_without_session_returns_401(base_url):
    assert ApiClient(base_url).register("sem-1").status_code == 401
