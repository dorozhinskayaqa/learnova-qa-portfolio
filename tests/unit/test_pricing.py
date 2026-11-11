"""Synthetic QA lab scenarios with independent expected outcomes."""
from datetime import datetime, timedelta, timezone

import pytest

from app.domain import pricing

pytestmark = pytest.mark.unit


@pytest.mark.parametrize("value, expected", [(0.49, 0), (0.5, 1), (1.5, 2), (2.5, 3), (50.4, 50), (82.5, 83)])
def test_round_half_up_is_not_bankers_rounding(value, expected):
    assert pricing.round_half_up(value) == expected


@pytest.mark.parametrize("price, months, expected", [(500, 10, 50), (505, 10, 51), (504, 10, 50), (990, 12, 83)])
def test_installment_sum(price, months, expected):
    assert pricing.installment_sum(price, months) == expected


@pytest.mark.parametrize("months", [0, -1])
def test_installment_period_must_be_positive(months):
    with pytest.raises(ValueError):
        pricing.installment_sum(500, months)


@pytest.mark.parametrize(
    "promo, personal, expected",
    [(0, 0, (0, None)), (20, 0, (20, "promo")), (0, 15, (15, "personal")),
     (20, 20, (20, "promo")), (10, 30, (30, "personal"))],
)
def test_effective_discount_takes_bigger_one(promo, personal, expected):
    assert pricing.effective_discount(promo, personal) == expected


def test_promo_percent_ignores_expired_promotion():
    now = datetime(2027, 1, 1, tzinfo=timezone.utc)
    active = {"percent": 20, "ends_at": (now + timedelta(seconds=1)).isoformat()}
    expired = {"percent": 20, "ends_at": now.isoformat()}
    assert pricing.promo_percent(active, now) == 20
    assert pricing.promo_percent(expired, now) == 0
    assert pricing.promo_percent(None, now) == 0


@pytest.mark.parametrize("price, expected", [(500, 15), (400, 12), (510, 15), (9, 0)])
def test_bonus_points_are_three_percent_of_current_price(price, expected):
    assert pricing.bonus_points_for(price) == expected


@pytest.mark.parametrize("amount, currency, expected", [(1500, "EUR", "€1,500"), (550, "USD", "$550")])
def test_money_format(amount, currency, expected):
    assert pricing.money(amount, currency) == expected


def test_convert_rounds_after_conversion():
    assert pricing.convert(25, "USD") == 28  # 27.5 -> 28
