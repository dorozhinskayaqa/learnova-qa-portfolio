"""Small, synthetic reviewer scenarios. No dependency on the test package."""
from copy import deepcopy

from .store import DEFAULT_TARIFF, DEFAULT_USER


def showcase(mode="shopper"):
    user = deepcopy(DEFAULT_USER)
    sem = {"id": "sem-1", "title": "Visual Reports Workshop", "category": "analytics",
           "country": "DE", "city": "Berlin", "date": "14–15 March 2027", "status": "active",
           "sold_out": False, "access_modes": ["subscription", "paid"], "price_eur": 500,
           "organizer": "learnova", "installments": {"available": True, "months": 10},
           "workshop_hours": 12, "language": "English", "promo": None,
           "options": [{"id": "core", "name": "Core", "status": "active", "price_eur": 500},
                       {"id": "plus", "name": "Plus", "status": "active", "price_eur": 800}]}
    course = {"id": "course-1", "type": "course", "title": "Data Workbench Series", "category": "analytics",
              "status": "active", "access_modes": ["free"] if mode == "online-free" else ["subscription"],
              "state": "record", "lessons": ["lesson-1", "lesson-2"], "previews": ["Course introduction"]}
    lessons = [{"id": f"lesson-{n}", "type": "lesson", "course_id": "course-1", "title": f"Lesson {n}: SQL workshop",
                "category": "analytics", "status": "active", "access_modes": course["access_modes"],
                "state": "record", "has_video": True, "previews": []} for n in (1, 2)]
    if mode in ("member", "online-credits"):
        user["subscription"] = {"status": "active", "tariff_id": "pro", "balance": 5, "topics": ["analytics"]}
    return {"platform": "app" if mode == "app" else "site", "user": user,
            "tariff": deepcopy(DEFAULT_TARIFF), "seminars": [sem], "online": [course, *lessons]}
