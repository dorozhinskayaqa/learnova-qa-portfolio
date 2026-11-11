"""Pure pricing rules of the demo platform.

Everything here is deterministic and side-effect free, so it is covered by
fast unit tests (tests/unit) in addition to the browser tests.
"""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal

# Demo exchange rates (EUR is the base currency of the catalog).
RATES = {"EUR": Decimal("1"), "USD": Decimal("1.10")}
SYMBOLS = {"EUR": "€", "USD": "$"}

BONUS_RATE = Decimal("0.03")  # 3 % of the purchase is returned as bonus points
POINT_VALUE_EUR = Decimal("1")  # 1 bonus point ~ 1 EUR (demo assumption)


def round_half_up(value) -> int:
    """Round to an integer: .49 goes down, .5 goes up (no banker's rounding)."""
    return int(Decimal(str(value)).quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def convert(amount_eur, currency: str) -> int:
    return round_half_up(Decimal(str(amount_eur)) * RATES[currency])


def money(amount: int, currency: str) -> str:
    return f"{SYMBOLS[currency]}{amount:,}"


def parse_dt(value: str | None) -> datetime | None:
    if not value:
        return None
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def promo_percent(promo: dict | None, now: datetime | None = None) -> int:
    """Percent of an active promotion, 0 if there is none or it has ended."""
    if not promo:
        return 0
    now = now or datetime.now(timezone.utc)
    ends_at = parse_dt(promo.get("ends_at"))
    if ends_at and ends_at <= now:
        return 0
    return int(promo.get("percent", 0))


def effective_discount(promo_pct: int, personal_pct: int) -> tuple[int, str | None]:
    """Promotional and personal discounts do not stack: the bigger one wins."""
    if promo_pct == 0 and personal_pct == 0:
        return 0, None
    if promo_pct >= personal_pct:
        return promo_pct, "promo"
    return personal_pct, "personal"


def discounted_eur(base_eur, percent: int) -> int:
    return round_half_up(Decimal(str(base_eur)) * (Decimal(100 - percent) / Decimal(100)))


def installment_sum(base_price_eur, months: int) -> int:
    """'Installments from <sum> per month' = base_price_in_eur / period, rounded half up."""
    if months <= 0:
        raise ValueError("installments period must be positive")
    return round_half_up(Decimal(str(base_price_eur)) / Decimal(months))


def bonus_points_for(current_price_eur) -> int:
    """Points earned for a purchase: current price in EUR x 0.03."""
    return round_half_up(Decimal(str(current_price_eur)) * BONUS_RATE)


def points_value(points: int, currency: str) -> int:
    return convert(Decimal(points) * POINT_VALUE_EUR, currency)


def plural(n: int, word: str) -> str:
    return f"{n} {word}" if n == 1 else f"{n} {word}s"
