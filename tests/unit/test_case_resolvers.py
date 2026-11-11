"""Synthetic QA lab scenarios with independent expected outcomes."""
import pytest

from app.domain import online, seminar
from tests.support.builders import subscription
from tests.support.cases import ONLINE_CASES, SEMINAR_CASES, online_case, seminar_case

pytestmark = pytest.mark.unit


@pytest.mark.parametrize("case", SEMINAR_CASES)
def test_seminar_presets_resolve_to_their_case(case):
    sc = seminar_case(case)
    assert seminar.resolve_case(sc.seminars[0], sc.user, sc.platform) == case


@pytest.mark.parametrize("case", ONLINE_CASES)
def test_online_presets_resolve_to_their_case(case):
    sc, pid = online_case(case)
    product = next(p for p in sc.online if p["id"] == pid)
    assert online.resolve_case(product, sc.user, sc.platform) == case


def test_sold_out_has_priority_over_access():
    sc = seminar_case('full', user_overrides={"seminar_tickets": {"sem-1": 1}})
    assert seminar.resolve_case(sc.seminars[0], sc.user, "site") == 'full'


def test_archived_has_priority_over_everything():
    sc = seminar_case('archived', seminar_overrides={"sold_out": True},
                      user_overrides={"subscription": subscription(), "seminar_tickets": {"sem-1": 1}})
    assert seminar.resolve_case(sc.seminars[0], sc.user, "site") == 'archived'


@pytest.mark.parametrize("platform, expected", [("site", 'credit_empty'), ("app", 'app_upgrade')])
def test_member_with_zero_balance(platform, expected):
    sc, pid = online_case('credit_empty')
    product = next(p for p in sc.online if p["id"] == pid)
    assert online.resolve_case(product, sc.user, platform) == expected


@pytest.mark.parametrize(
    "case, platform, expected",
    [('owned_series_upgrade', "site", "price"), ('owned_series_app', "app", "video"), ('owned_session_record_app', "app", None), ('trial_ended_app', "app", "video"),
     ('trial_offer_app', "app", "video"), ('owned_session_scheduled', "site", None), ('archived_content', "site", "video")],
)
def test_pinned_source(case, platform, expected):
    assert online.pinned_source(case, platform) == expected
