import pytest

from app.domain.online import credits_needed
from app.domain.seminar import build_view
from tests.support.cases import online_case, seminar_case

pytestmark = pytest.mark.unit


@pytest.mark.parametrize("value,visible", [(False, False), (None, False), (0, True), (True, True), (12, True), ("Unlimited", True), ("", True)])
@pytest.mark.parametrize("display", ["block", "both", "popup"])
def test_tariff_attribute_filter_distinguishes_zero_from_boolean(value, visible, display):
    sc = seminar_case('plan_offer', tariff_overrides={"attributes": [{"label": "Extra sessions", "value": value, "display": display}]})
    details = build_view(sc.seminars[0], sc.user, sc.tariff, sc.platform)["panels"][0]["details"]
    assert any(line.startswith("Extra sessions") for line in details) is (visible and display != "popup")


@pytest.mark.parametrize("owned,expected", [([], 2), (["lesson-1"], 1), (["lesson-1", "lesson-2"], 0), (["course-1"], 0)])
def test_only_missing_lessons_require_credits(owned, expected):
    sc, _ = online_case('credit_offer')
    sc.user["access"] = owned
    assert credits_needed(sc.online[0], sc.user) == expected
