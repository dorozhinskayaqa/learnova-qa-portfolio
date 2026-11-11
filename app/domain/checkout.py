"""Checkout contract for the fictional demo, independent of HTTP transport."""
from dataclasses import dataclass

from . import pricing, seminar


class RuleError(Exception):
    def __init__(self, message, status=422):
        self.message, self.status = message, status
        super().__init__(message)


@dataclass(frozen=True)
class Quote:
    title: str
    line: str
    total_eur: int
    qty: int
    option: str | None


def included(option):
    return option.get("membership_included", option["id"] == "core") is True


def selected_option(sem, option_id, *, membership=False):
    if option_id is not None and not isinstance(option_id, str):
        raise RuleError("option must be a string or null")
    options = seminar.active_options(sem)
    if option_id is None:
        return next((o for o in options if not membership or included(o)), None)
    opt = next((o for o in options if o["id"] == option_id), None)
    if opt is None:
        raise RuleError("unknown or inactive option")
    if membership and not included(opt):
        raise RuleError("Pass covers the Core option only", 403)
    return opt


def quote(sess, item, qty=1, option=None, *, now=None, context=None):
    if not isinstance(item, str) or ":" not in item:
        raise RuleError("unknown item")
    if type(qty) is not int or not 1 <= qty <= 10:
        raise RuleError("qty must be an integer between 1 and 10")
    kind, item_id = item.split(":", 1)
    if kind == "tariff":
        t = sess["tariff"]
        if item_id != t["id"]:
            raise RuleError("unknown item")
        if qty != 1:
            raise RuleError("Pass quantity must be 1")
        if context is not None and not isinstance(context, str):
            raise RuleError("context must be a string or null")
        if context is not None:
            sem = sess["seminars"].get(context)
            if sem is None:
                raise RuleError("unknown seminar context")
            selected_option(sem, option, membership=True)
        elif option is not None:
            raise RuleError("option requires a seminar context")
        total = pricing.discounted_eur(t["price_eur"], pricing.promo_percent(t.get("promo"), now))
        return Quote(f"{t['name']} Pass", "1 year", total, 1, option)
    if kind != "seminar" or item_id not in sess["seminars"]:
        raise RuleError("unknown item")
    sem = sess["seminars"][item_id]
    if sem.get("status") != "active" or sem.get("sold_out"):
        raise RuleError("seminar is not available", 409)
    if "paid" not in sem.get("access_modes", []):
        raise RuleError("paid access is not available", 403)
    opt = selected_option(sem, option)
    base = opt["price_eur"] if opt else sem["price_eur"]
    pct, _ = pricing.effective_discount(pricing.promo_percent(sem.get("promo"), now), sess["user"].get("personal_discount", 0))
    total = pricing.discounted_eur(base, pct) * qty
    title = sem["title"] + (f" - {opt['name']} option" if opt and option is not None else "")
    return Quote(title, pricing.plural(qty, "ticket"), total, qty, opt["id"] if opt else None)
