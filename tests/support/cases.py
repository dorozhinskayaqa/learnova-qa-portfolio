"""Synthetic QA lab scenarios with independent expected outcomes."""
from __future__ import annotations

from datetime import timedelta

from .builders import Scenario, course, iso, lesson, seminar, subscription, user, utcnow

SEMINAR_ID = "sem-1"
COURSE_ID = "course-1"
LESSON_ID = "lesson-1"

BOTH = ["subscription", "paid"]

_SEMINAR_PRESETS = {
    'archived': dict(seminar=dict(status="archived"), user={}, platform="site"),
    'full': dict(seminar=dict(sold_out=True), user={}, platform="site"),
    'enrolled_member_only': dict(seminar=dict(access_modes=["subscription"]), user=dict(seminar_tickets={SEMINAR_ID: 2}), platform="site"),
    'enrolled_paid': dict(seminar=dict(access_modes=BOTH), user=dict(seminar_tickets={SEMINAR_ID: 2}), platform="site"),
    'ticket_only': dict(seminar=dict(access_modes=["paid"]), user={}, platform="site"),
    'member_eligible': dict(seminar=dict(access_modes=BOTH), user=dict(subscription=subscription(balance=5)), platform="site"),
    'plan_offer': dict(seminar=dict(access_modes=["subscription"]), user={}, platform="site"),
    'app_plan_notice': dict(seminar=dict(access_modes=["subscription"]), user={}, platform="app"),
    'dual_offer': dict(seminar=dict(access_modes=BOTH), user={}, platform="site"),
    'app_ticket': dict(seminar=dict(access_modes=BOTH), user={}, platform="app"),
}

SEMINAR_CASES = list(_SEMINAR_PRESETS)


def seminar_case(case: str, *, platform: str | None = None, seminar_overrides: dict | None = None,
                 user_overrides: dict | None = None, tariff_overrides: dict | None = None) -> Scenario:
    preset = _SEMINAR_PRESETS[case]
    sc = Scenario(
        platform=platform or preset["platform"],
        user=user(**{**preset["user"], **(user_overrides or {})}),
        seminars=[seminar(SEMINAR_ID, **{**preset["seminar"], **(seminar_overrides or {})})],
    )
    if tariff_overrides:
        sc.tariff.update(tariff_overrides)
    return sc


# ---------------------------------------------------------------- online content
FREE = ["free"]
SUB = ["subscription"]
UNLIMITED = subscription(balance="unlimited")


def _online(target: str, *, course_kw=None, lesson_kw=None, user_kw=None, platform="site"):
    c = course(COURSE_ID, **(course_kw or {}))
    l1 = lesson("lesson-1", COURSE_ID, **{"access_modes": c["access_modes"], **(lesson_kw or {})})
    l2 = lesson("lesson-2", COURSE_ID, access_modes=l1["access_modes"])
    sc = Scenario(platform=platform, user=user(**(user_kw or {})), online=[c, l1, l2])
    return sc, (COURSE_ID if target == "course" else LESSON_ID)


def _future(hours=30):
    return iso(utcnow() + timedelta(hours=hours))


_ONLINE_PRESETS = {
    'owned_series_upcoming': lambda: _online("course", course_kw=dict(state="future"), user_kw=dict(access=[COURSE_ID])),
    'owned_series_member': lambda: _online("course", user_kw=dict(access=[COURSE_ID], subscription=subscription())),
    'owned_series_upgrade': lambda: _online("course", user_kw=dict(access=[COURSE_ID])),
    'owned_series_app': lambda: _online("course", user_kw=dict(access=[COURSE_ID]), platform="app"),
    'owned_session_scheduled': lambda: _online("lesson", lesson_kw=dict(state="future", starts_at=_future()), user_kw=dict(access=[LESSON_ID])),
    'owned_session_live': lambda: _online("lesson", lesson_kw=dict(state="live"), user_kw=dict(access=[LESSON_ID])),
    'owned_session_preparing': lambda: _online("lesson", lesson_kw=dict(state="live", has_video=False), user_kw=dict(access=[LESSON_ID])),
    'owned_session_record_member': lambda: _online("lesson", user_kw=dict(access=[LESSON_ID], subscription=subscription())),
    'owned_session_record_guest': lambda: _online("lesson", user_kw=dict(access=[LESSON_ID])),
    'owned_session_record_app': lambda: _online("lesson", user_kw=dict(access=[LESSON_ID]), platform="app"),
    'owned_session_no_recording': lambda: _online("lesson", lesson_kw=dict(has_video=False), user_kw=dict(access=[LESSON_ID])),
    'archived_content': lambda: _online("course", course_kw=dict(status="archived")),
    'trial_ended_web': lambda: _online("course", course_kw=dict(access_modes=FREE), user_kw=dict(historical_access=[COURSE_ID])),
    'trial_ended_app': lambda: _online("course", course_kw=dict(access_modes=FREE), user_kw=dict(historical_access=[COURSE_ID]), platform="app"),
    'included_free_series': lambda: _online("course", course_kw=dict(access_modes=FREE), user_kw=dict(subscription=subscription(balance=3))),
    'included_free_session': lambda: _online("lesson", course_kw=dict(access_modes=FREE), user_kw=dict(subscription=subscription(balance=3))),
    'trial_offer_web': lambda: _online("course", course_kw=dict(access_modes=FREE)),
    'trial_offer_app': lambda: _online("course", course_kw=dict(access_modes=FREE), platform="app"),
    'unlimited_series': lambda: _online("course", user_kw=dict(subscription=UNLIMITED)),
    'unlimited_session': lambda: _online("lesson", user_kw=dict(subscription=UNLIMITED)),
    'credit_offer': lambda: _online("course", user_kw=dict(subscription=subscription(balance=5))),
    'credit_empty': lambda: _online("course", user_kw=dict(subscription=subscription(balance=0))),
    'app_upgrade': lambda: _online("course", platform="app"),
    'web_upgrade': lambda: _online("course"),
}

ONLINE_CASES = list(_ONLINE_PRESETS)


def online_case(case: str) -> tuple[Scenario, str]:
    """Return (scenario, id of the product the case is about)."""
    return _ONLINE_PRESETS[case]()
