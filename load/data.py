"""Fictional catalog used by the load test: 20 seminars and 3 courses with lessons."""
from __future__ import annotations

from tests.support.builders import Scenario, course, lesson, option, promo, seminar, subscription, user

SEMINAR_IDS = [f"sem-{i}" for i in range(1, 21)]
COURSE_IDS = ["course-1", "course-2", "course-3"]
ONLINE_IDS = COURSE_IDS + [f"{c}-lesson-{n}" for c in COURSE_IDS for n in (1, 2)]


def _seminars() -> list[dict]:
    items = []
    for i, sid in enumerate(SEMINAR_IDS, start=1):
        kw: dict = {"title": f"Workshop #{i}", "category": ["analytics", "design", "management"][i % 3]}
        if i % 10 == 0:
            kw["status"] = "archived"
        elif i % 7 == 0:
            kw["sold_out"] = True
        if i % 4 == 0:
            kw["access_modes"] = ["paid"]
        if i % 3 == 0:
            kw["promo"] = promo(15)
        if i % 5 == 0:
            kw["options"] = [option("core"), option("plus", "Plus", price_eur=800)]
        items.append(seminar(sid, **kw))
    return items


def _online() -> list[dict]:
    items = []
    for n, cid in enumerate(COURSE_IDS, start=1):
        modes = ["free"] if n == 1 else ["subscription"]
        lessons = [f"{cid}-lesson-1", f"{cid}-lesson-2"]
        items.append(course(cid, lessons=lessons, title=f"Online course #{n}", access_modes=modes))
        items += [lesson(lid, cid, access_modes=modes) for lid in lessons]
    return items


def visitor() -> dict:
    return Scenario(user=user(), seminars=_seminars(), online=_online()).to_json()


def member() -> dict:
    sub = subscription(balance="unlimited", topics=sorted({s["category"] for s in _seminars()}))
    return Scenario(user=user(subscription=sub), seminars=_seminars(), online=_online()).to_json()


# seminars a member can register for: active, not sold out, sold for subscription
REGISTRABLE = [s["id"] for s in _seminars()
               if s["status"] == "active" and not s["sold_out"] and "subscription" in s["access_modes"]]

# sold only for money and still on sale: tickets can be bought, membership registration is not possible
PAID_ONLY = [s["id"] for s in _seminars()
             if s["status"] == "active" and not s["sold_out"] and s["access_modes"] == ["paid"]]
