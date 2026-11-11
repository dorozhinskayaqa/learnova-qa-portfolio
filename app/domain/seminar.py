"""Business rules for in-person seminars: which price-block case applies and what it shows."""
from __future__ import annotations

from datetime import datetime, timezone

from . import pricing

OPTION_POPUP_CASES = {'enrolled_paid', 'ticket_only', 'member_eligible', 'plan_offer', 'dual_offer', 'app_ticket'}
NO_PINNED_TIMER_CASES = {'archived', 'full', 'member_eligible', 'app_plan_notice'}


# ---------------------------------------------------------------- helpers
def active_subscription(user: dict) -> dict | None:
    sub = user.get("subscription")
    if sub and sub.get("status") in ("active", "renewal_window"):
        return sub
    return None


def has_balance(sub: dict) -> bool:
    return sub.get("balance") == "unlimited" or int(sub.get("balance") or 0) > 0


def tickets_of(user: dict, seminar: dict) -> int:
    return int(user.get("seminar_tickets", {}).get(seminar["id"], 0))


def active_options(seminar: dict) -> list[dict]:
    return [o for o in seminar.get("options", []) if o.get("status") == "active"]


def has_attendance_options(seminar: dict) -> bool:
    return len(active_options(seminar)) >= 2


def membership_eligible(user: dict, seminar: dict) -> bool:
    sub = active_subscription(user)
    return bool(
        sub
        and has_balance(sub)
        and seminar.get("category") in sub.get("topics", [])
        and "subscription" in seminar.get("access_modes", [])
    )


# ---------------------------------------------------------------- case resolver
def resolve_case(seminar: dict, user: dict, platform: str) -> str:
    """Return the spec case id (a named workshop state) for the price block."""
    if seminar.get("status") == "archived":
        return 'archived'
    if seminar.get("sold_out"):
        return 'full'
    modes = set(seminar.get("access_modes", []))
    if tickets_of(user, seminar) > 0:
        return 'enrolled_member_only' if modes == {"subscription"} else 'enrolled_paid'
    if membership_eligible(user, seminar):
        return 'member_eligible'
    if modes == {"paid"}:
        return 'ticket_only'
    if modes == {"subscription"}:
        return 'plan_offer' if platform == "site" else 'app_plan_notice'
    return 'dual_offer' if platform == "site" else 'app_ticket'


# ---------------------------------------------------------------- view model
def _ticket_panel(seminar, user, now):
    currency = user.get("currency", "EUR")
    options = active_options(seminar)
    base_eur = options[0]["price_eur"] if options else seminar["price_eur"]
    promo = pricing.promo_percent(seminar.get("promo"), now)
    personal = int(user.get("personal_discount", 0))
    pct, source = pricing.effective_discount(promo, personal)
    current_eur = pricing.discounted_eur(base_eur, pct)

    installments = None
    inst = seminar.get("installments") or {}
    if seminar.get("organizer") == "learnova" and inst.get("available"):
        installments = pricing.money(pricing.installment_sum(base_eur, inst["months"]), "EUR")

    return {
        "kind": "ticket",
        "title": "Single workshop",
        "price": f"{pricing.money(pricing.convert(current_eur, currency), currency)} per ticket",
        "old_price": pricing.money(pricing.convert(base_eur, currency), currency) if pct else None,
        "discount_source": source,
        "installments": installments,
        "bonus": _bonus_text(user, current_eur, "this event"),
        "details": [
            *([f"{seminar['workshop_hours']} workshop hours"] if seminar.get("workshop_hours") else []),
            f"Language: {seminar.get('language', 'English')}",
        ],
        "promo_pct": promo,
        "promo_ends_at": (seminar.get("promo") or {}).get("ends_at") if promo else None,
        "show_timer": promo > 0 and promo > personal,
    }


def _subscription_panel(seminar, user, tariff, now):
    currency = user.get("currency", "EUR")
    promo = pricing.promo_percent(tariff.get("promo"), now)
    current_eur = pricing.discounted_eur(tariff["price_eur"], promo)
    ticket_line = (
        "Ticket of this event - Core option"
        if has_attendance_options(seminar)
        else "Ticket of this event"
    )
    attributes = [
        a for a in tariff.get("attributes", [])
        if a.get("display") in ("block", "both") and a.get("value") is not False and a.get("value") is not None
    ]
    installments = None
    inst = tariff.get("installments") or {}
    if inst.get("available"):
        installments = pricing.money(pricing.installment_sum(tariff["price_eur"], inst["months"]), "EUR")
    return {
        "kind": "subscription",
        "title": f"{tariff['name']} Pass",
        "price": f"{pricing.money(pricing.convert(current_eur, currency), currency)} per year",
        "old_price": pricing.money(pricing.convert(tariff["price_eur"], currency), currency) if promo else None,
        "installments": installments,
        "bonus": _bonus_text(user, current_eur, "Pass purchase!"),
        "included_title": f"What's included in {tariff['name']}",
        "details": [ticket_line] + [
            a["label"] if a["value"] is True else f"{a['label']}: {a['value']}" for a in attributes
        ],
        "promo_pct": promo,
        "promo_ends_at": (tariff.get("promo") or {}).get("ends_at") if promo else None,
        "show_timer": promo > 0,
    }


def _bonus_text(user, current_eur, target):
    balance = int(user.get("bonus_points", 0))
    currency = user.get("currency", "EUR")
    if balance > 0:
        return f"{balance} bonus points to spend on {target}"
    earn = pricing.bonus_points_for(current_eur)
    value = pricing.money(pricing.points_value(earn, currency), currency)
    return f"+ {earn} bonus points (≈{value}) for this purchase"


def build_view(seminar: dict, user: dict, tariff: dict, platform: str, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    case = resolve_case(seminar, user, platform)
    currency = user.get("currency", "EUR")
    tickets = tickets_of(user, seminar)
    in_wishlist = seminar["id"] in user.get("wishlist", [])
    vm = {
        "case": case,
        "card_variant": "primary" if case == 'member_eligible' else "info",
        "tickets": pricing.plural(tickets, "ticket") if tickets else None,
        "in_wishlist": in_wishlist,
        "options": active_options(seminar),
        "options_popup": case in OPTION_POPUP_CASES and has_attendance_options(seminar),
        "panels": [],
        "status": None,
        "text": None,
        "show_heart": case != 'archived',
        "pinned_timer_allowed": case not in NO_PINNED_TIMER_CASES,
        "has_main_control": case not in ('enrolled_member_only', 'app_plan_notice'),
    }
    if case == 'archived':
        vm.update(status="Archived", text="Booking has closed. Browse the workshop collection for another date.")
    elif case == 'full':
        vm.update(status="Sold out", text="Leave your details to hear about a newly released seat.")
    elif case == 'enrolled_member_only':
        vm.update(status="Seat reserved")
    elif case in ('enrolled_paid', 'ticket_only', 'app_ticket'):
        vm["panels"] = [_ticket_panel(seminar, user, now)]
    elif case == 'member_eligible':
        opts = has_attendance_options(seminar)
        vm.update(
            text="Use a Pass credit for the Core ticket." if opts
            else "Use a Pass credit to reserve your seat.",
            old_price=pricing.money(pricing.convert(seminar["price_eur"], currency), currency)
            if seminar.get("price_eur") else None,
        )
    elif case == 'plan_offer':
        vm.update(text="Explore the workshop collection with a Pass.")
        vm["panels"] = [_subscription_panel(seminar, user, tariff, now)]
    elif case == 'app_plan_notice':
        vm.update(status="A Studio Pass includes this workshop.",
                  text="Pass purchases are available in the web checkout.")
    elif case == 'dual_offer':
        vm["panels"] = [_subscription_panel(seminar, user, tariff, now), _ticket_panel(seminar, user, now)]
    return vm
