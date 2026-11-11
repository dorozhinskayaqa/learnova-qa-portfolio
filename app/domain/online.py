"""Business rules for online courses and lessons (the 'Digital resource controls' spec)."""
from __future__ import annotations

from .seminar import active_subscription
from .pricing import parse_dt

PRIMARY, DANGER, INFO = "primary", "danger", "info"

# case -> (card control variant or None, video text, [(label, variant, action)], price block?)
# Actions are interpreted by the template/JS:
#   play            select the first lesson and play from the saved position
#   tariffs_popup   open the pop-up with subscription tariffs
#   catalog         go to the online catalog with the same category
#   checkout_tariff go to Checkout for the Pass tariff
#   anchor_price    scroll to the price block (or the lead form that replaces it on App mode)
#   grant_play      grant access (free / subscription) and play the first lesson
#   confirm_credits open the 'Use session credits' pop-up
CASES: dict[str, dict] = {
    'owned_series_upcoming': {"card": PRIMARY, "text": "In access", "controls": [("Watch", PRIMARY, "play")], "price": False},
    'owned_series_member': {"card": PRIMARY, "text": "In access", "controls": [("Watch", PRIMARY, "play")], "price": False},
    'owned_series_upgrade': {"card": PRIMARY, "text": "Keep learning with a Studio Pass.",
           "controls": [("Watch", PRIMARY, "play"), ("Explore Pass options", DANGER, "tariffs_popup")], "price": True},
    'owned_series_app': {"card": PRIMARY, "text": "In access", "controls": [("Watch", PRIMARY, "play")], "price": True},
    'owned_session_scheduled': {"card": PRIMARY, "text": "Start {start}", "controls": [], "price": False, "countdown": True},
    'owned_session_live': {"card": PRIMARY, "text": None, "controls": [], "price": False},
    'owned_session_preparing': {"card": PRIMARY, "text": "The live room is being prepared.", "controls": [], "price": False},
    'owned_session_record_member': {"card": PRIMARY, "text": None, "controls": [], "price": False},
    'owned_session_record_guest': {"card": PRIMARY, "text": None, "controls": [], "price": True},
    'owned_session_record_app': {"card": PRIMARY, "text": None, "controls": [], "price": True},
    'owned_session_no_recording': {"card": PRIMARY, "text": "A recording is not available for this session.", "controls": [], "price": False},
    'archived_content': {"card": None, "text": "This item has been retired. Browse related resources.",
          "controls": [("Go to catalog", DANGER, "catalog")], "price": False, "preview": True},
    'trial_ended_web': {"card": PRIMARY, "text": "Your preview period has ended. Choose a Pass to continue.",
          "controls": [("Choose a Pass", DANGER, "checkout_tariff")], "price": True, "preview": True},
    'trial_ended_app': {"card": PRIMARY, "text": "Your preview period has ended. Choose a Pass to continue.",
          "controls": [("Choose a Pass", DANGER, "anchor_price")], "price": True, "preview": True},
    'included_free_series': {"card": PRIMARY, "text": "Included in your Pass. Open the first session when ready.",
          "controls": [("Watch", PRIMARY, "grant_play")], "price": False, "preview": True},
    'included_free_session': {"card": PRIMARY, "text": None, "controls": [], "price": False},
    'trial_offer_web': {"card": PRIMARY, "text": "Try the series for 48 hours or choose a Studio Pass.",
          "controls": [("Try for 48 hours", PRIMARY, "grant_play"),
                       ("Explore Pass options", DANGER, "checkout_tariff")], "price": True},
    'trial_offer_app': {"card": PRIMARY, "text": "Start a 48-hour preview or explore Pass options.",
          "controls": [("Try for 48 hours", PRIMARY, "grant_play"),
                       ("Explore Pass options", DANGER, "anchor_price")], "price": True},
    'unlimited_series': {"card": PRIMARY, "text": "Your Pass includes this series.",
           "controls": [("Watch", PRIMARY, "grant_play")], "price": False, "preview": True},
    'unlimited_session': {"card": PRIMARY, "text": "In access", "controls": [("Watch", PRIMARY, "grant_play")], "price": False},
    'credit_offer': {"card": PRIMARY, "text": "Open this series using {credits} session credits.",
           "controls": [("Watch", PRIMARY, "confirm_credits")], "price": False, "preview": True},
    'credit_empty': {"card": INFO, "text": "Your credit balance is empty. Review Pass options.",
           "controls": [("Watch", DANGER, "anchor_price")], "price": True, "preview": True},
    'app_upgrade': {"card": INFO, "text": "A Studio Pass unlocks this resource.",
           "controls": [("Watch", DANGER, "anchor_price")], "price": True, "preview": True},
    'web_upgrade': {"card": INFO, "text": "Explore this resource and {catalog_hours} workshop hours with a Pass.",
           "controls": [("Watch", DANGER, "anchor_price")], "price": True, "preview": True},
}

HEART_CASES = {'credit_offer', 'credit_empty', 'app_upgrade', 'web_upgrade'}


def in_access(product: dict, user: dict) -> bool:
    access = set(user.get("access", []))
    return product["id"] in access or (product["type"] == "lesson" and product.get("course_id") in access)


def resolve_case(product: dict, user: dict, platform: str) -> str:
    site = platform == "site"
    if product.get("status") == "archived":
        return 'archived_content'
    sub = active_subscription(user)
    modes = set(product.get("access_modes", []))
    is_course = product["type"] == "course"

    if in_access(product, user):
        if is_course:
            if product["state"] == "future":
                return 'owned_series_upcoming'
            if sub:
                return 'owned_series_member'
            return 'owned_series_upgrade' if site else 'owned_series_app'
        state, video = product["state"], product.get("has_video", True)
        if state == "future":
            return 'owned_session_scheduled'
        if state == "live":
            return 'owned_session_live' if video else 'owned_session_preparing'
        if not video:
            return 'owned_session_no_recording'
        if sub:
            return 'owned_session_record_member'
        return 'owned_session_record_guest' if site else 'owned_session_record_app'

    if "free" in modes:
        if sub:
            return 'included_free_series' if is_course else 'included_free_session'
        if product["id"] in user.get("historical_access", []):
            return 'trial_ended_web' if site else 'trial_ended_app'
        if sub:
            return 'included_free_series' if is_course else 'included_free_session'
        return 'trial_offer_web' if site else 'trial_offer_app'

    if sub:
        if sub.get("balance") == "unlimited":
            return 'unlimited_series' if is_course else 'unlimited_session'
        if int(sub.get("balance") or 0) > 0:
            return 'credit_offer'
        if site:
            return 'credit_empty'
    return 'web_upgrade' if site else 'app_upgrade'


def pinned_source(case: str, platform: str) -> str | None:
    """Where the pinned (mobile) control comes from: 'price', 'video' or None.

    On the site the price block holds the main control. On App mode a lead form
    replaces the price block and its control is ignored, so the video-block
    control is pinned instead (see docs/spec-review.md, the public lab specification).
    """
    cfg = CASES[case]
    if cfg["price"] and platform == "site":
        return "price"
    if cfg["controls"]:
        return "video"
    return None


def first_lesson_id(product: dict) -> str | None:
    if product["type"] == "course":
        lessons = product.get("lessons") or []
        return lessons[0] if lessons else None
    return product["id"]


def play_href(product: dict) -> str:
    if product["type"] == "course":
        return f"/online/{product['id']}?lesson={first_lesson_id(product)}&autoplay=1"
    return f"/online/{product['id']}?autoplay=1"


def card_href(product: dict, case: str) -> str:
    """Where the 'Play' icon / 'Watch' control of a product card leads."""
    if case in ('owned_series_upcoming', 'owned_series_member', 'owned_series_upgrade', 'owned_series_app', 'unlimited_session'):
        return play_href(product)
    if case in ('owned_session_live', 'owned_session_record_member', 'owned_session_record_guest', 'owned_session_record_app'):
        return play_href(product)
    if case == 'app_upgrade':
        return f"/online/{product['id']}#price-block"
    return f"/online/{product['id']}"


def credits_needed(product: dict, user: dict | None = None) -> int:
    access = set((user or {}).get("access", []))
    if product["id"] in access:
        return 0
    return sum(lid not in access for lid in product.get("lessons", [])) if product["type"] == "course" else 1


def expire_access(user: dict, now):
    for item, end in list(user.get("access_expires", {}).items()):
        if parse_dt(end) <= now:
            if item in user["access"]:
                user["access"].remove(item)
            if item not in user["historical_access"]:
                user["historical_access"].append(item)
            del user["access_expires"][item]

