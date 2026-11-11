"""Synthetic QA lab scenarios with independent expected outcomes."""
from __future__ import annotations

import copy
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta, timezone


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def promo(percent: int, ends_in: timedelta = timedelta(days=2, hours=3)) -> dict:
    return {"percent": percent, "ends_at": iso(utcnow() + ends_in)}


def option(id: str, name: str | None = None, status: str = "active", price_eur: int = 500) -> dict:
    return {"id": id, "name": name or id.title(), "status": status, "price_eur": price_eur}


def seminar(id: str = "sem-1", **overrides) -> dict:
    data = {
        "id": id,
        "title": "Visual Reports Workshop",
        "category": "analytics",
        "country": "DE",
        "city": "Berlin",
        "date": "14-15 March 2027",
        "status": "active",
        "sold_out": False,
        "access_modes": ["subscription", "paid"],
        "price_eur": 500,
        "promo": None,
        "options": [],
        "organizer": "learnova",
        "installments": {"available": True, "months": 10},
        "workshop_hours": 12,
        "language": "English",
    }
    data.update(overrides)
    return data


def subscription(balance: int | str = 5, topics=("analytics",), status: str = "active") -> dict:
    return {"status": status, "tariff_id": "pro", "balance": balance, "topics": list(topics)}


def user(**overrides) -> dict:
    data = {"name": "Alex Tester", "currency": "EUR", "bonus_points": 0, "personal_discount": 0,
            "subscription": None, "seminar_tickets": {}, "wishlist": [], "access": [],
            "historical_access": [], "playback": {}}
    data.update(overrides)
    return data


def tariff(**overrides) -> dict:
    data = {
        "id": "pro", "name": "Studio", "price_eur": 990, "promo": None,
        "installments": {"available": True, "months": 12}, "catalog_hours": "120+", "balance": 12,
        "topics": ["analytics", "design", "writing"],
        "attributes": [
            {"label": "Online courses", "value": "Unlimited", "display": "block"},
            {"label": "Priority support", "value": True, "display": "both"},
            {"label": "Private mentoring", "value": False, "display": "block"},
            {"label": "Exclusive webinars", "value": None, "display": "both"},
            {"label": "Members lounge", "value": "Yes", "display": "popup"},
        ],
    }
    data.update(overrides)
    return data


def course(id: str = "course-1", lessons=("lesson-1", "lesson-2"), **overrides) -> dict:
    data = {"id": id, "type": "course", "title": "Data Workbench Series", "category": "analytics",
            "status": "active", "access_modes": ["subscription"], "state": "record",
            "lessons": list(lessons), "previews": ["Trailer: course overview"]}
    data.update(overrides)
    return data


def lesson(id: str = "lesson-1", course_id: str = "course-1", **overrides) -> dict:
    n = id.rsplit("-", 1)[-1]
    data = {"id": id, "type": "lesson", "course_id": course_id, "title": f"Lesson {n}: Joins and aggregations",
            "category": "analytics", "status": "active", "access_modes": ["subscription"],
            "state": "record", "has_video": True, "starts_at": None, "previews": ["Trailer: lesson teaser"]}
    data.update(overrides)
    return data


@dataclass
class Scenario:
    platform: str = "site"
    now: str | None = None
    user: dict = field(default_factory=user)
    seminars: list = field(default_factory=list)
    online: list = field(default_factory=list)
    tariff: dict = field(default_factory=tariff)

    def to_json(self) -> dict:
        return copy.deepcopy(asdict(self))
