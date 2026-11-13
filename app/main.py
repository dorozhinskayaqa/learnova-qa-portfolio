"""Learnova - a fictional learning platform used as the system under test.

Interactive demo: python -m app.demo (http://127.0.0.1:5005)
"""
from __future__ import annotations

import os
import hashlib
import json
import re
import uuid
from datetime import datetime, timezone, timedelta

from flask import Flask, abort, jsonify, redirect, render_template, request, g

from .domain import online, pricing, seminar
from .store import Store
from .domain.checkout import RuleError, quote, selected_option

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
EVENTS_MAILBOX = "events@learnova.example"


def create_app(test_api: bool | None = None, *, db_path=None, clock=None) -> Flask:
    app = Flask(__name__)
    if test_api is None:
        test_api = os.environ.get("LEARNOVA_TEST_API", "0") == "1"

    store = Store(db_path or os.environ.get("LEARNOVA_DB"))
    app.extensions["store"] = store
    app.config["NOW"] = clock or (lambda: datetime.now(timezone.utc))

    def now(sess=None):
        value = (sess or {}).get("now")
        return pricing.parse_dt(value) if value else app.config["NOW"]()

    class Rollback(Exception):
        pass

    @app.before_request
    def begin_session():
        g.transaction = None
        g.session = None
        sid = request.cookies.get("sid")
        if sid and request.path not in ("/demo", "/__test__/scenario", "/health") and not request.path.startswith("/static/"):
            g.transaction = store.transaction(sid)
            g.session = g.transaction.__enter__()
            if g.session:
                online.expire_access(g.session["user"], now(g.session))

    def finish(commit):
        tx = g.pop("transaction", None)
        if tx:
            if commit:
                tx.__exit__(None, None, None)
            else:
                tx.__exit__(Rollback, Rollback(), None)

    @app.after_request
    def commit_session(response):
        finish(response.status_code < 400)
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @app.teardown_request
    def rollback_unfinished(_error):
        finish(False)

    def session_or_401():
        if g.session is None:
            abort(401)
        return g.session

    session_or_page = session_or_401

    def body_json():
        value = request.get_json(silent=True)
        if not isinstance(value, dict):
            raise RuleError("body must be a JSON object")
        return value

    @app.errorhandler(RuleError)
    def rule_error(error):
        return jsonify(error=error.message), error.status

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    @app.errorhandler(401)
    def _unauth(_):
        return jsonify(error="unauthorized"), 401

    @app.errorhandler(404)
    def _nf(_):
        return jsonify(error="not found"), 404

    @app.errorhandler(500)
    def _internal(_):
        return jsonify(error="internal server error"), 500

    @app.context_processor
    def _globals():
        return {"brand": "Learnova"}

    # ------------------------------------------------------------ test-only API
    if test_api:
        @app.post("/__test__/scenario")
        def create_scenario():
            sid = store.create(body_json())
            resp = jsonify(sid=sid)
            resp.set_cookie("sid", sid, httponly=True, samesite="Lax")
            return resp, 201

        @app.get("/__test__/state")
        def state():
            sess = session_or_401()
            return jsonify({k: v for k, v in sess.items() if k in ("user", "outbox", "grants", "orders")})

        @app.post("/__test__/clock")
        def set_clock():
            sess = session_or_401()
            value = body_json().get("now")
            try:
                dt = pricing.parse_dt(value)
                if dt is None or dt.tzinfo is None:
                    raise ValueError()
            except (TypeError, ValueError, AttributeError):
                raise RuleError("now must be an ISO timestamp with timezone")
            sess["now"] = dt.isoformat()
            online.expire_access(sess["user"], dt)
            return jsonify(now=sess["now"])

        @app.get("/demo")
        def demo():
            # Only the explicit demo/test configuration exposes this bootstrap.
            from .demo_data import showcase
            mode = request.args.get("scenario", "shopper")
            sid = store.create(showcase(mode))
            resp = redirect("/online/course-1" if mode.startswith("online") else "/seminars/sem-1")
            resp.set_cookie("sid", sid, httponly=True, samesite="Lax")
            return resp

    # ------------------------------------------------------------ pages
    @app.get("/")
    def index():
        if test_api and g.session is None:
            return redirect("/demo")
        return redirect("/catalog/in-person")

    @app.get("/catalog/in-person")
    def catalog_in_person():
        sess = session_or_page()
        category = request.args.get("category")
        items = [
            {"seminar": s, "vm": seminar.build_view(s, sess["user"], sess["tariff"], sess["platform"], now(sess))}
            for s in sess["seminars"].values()
            if not category or s.get("category") == category
        ]
        return render_template("catalog_in_person.html", items=items, category=category, sess=sess)

    @app.get("/catalog/online")
    def catalog_online():
        sess = session_or_page()
        category = request.args.get("category")
        items = []
        for p in sess["online"].values():
            if category and p.get("category") != category:
                continue
            case = online.resolve_case(p, sess["user"], sess["platform"])
            items.append({"p": p, "case": case, "cfg": online.CASES[case], "href": online.card_href(p, case)})
        return render_template("catalog_online.html", items=items, category=category, sess=sess)

    @app.get("/seminars/<sid_>")
    def seminar_pdp(sid_):
        sess = session_or_page()
        sem = sess["seminars"].get(sid_) or abort(404)
        vm = seminar.build_view(sem, sess["user"], sess["tariff"], sess["platform"], now(sess))
        return render_template("seminar_pdp.html", s=sem, vm=vm, sess=sess, tariff=sess["tariff"],
                               paid=request.args.get("paid"))

    @app.get("/online/<pid>")
    def online_pdp(pid):
        sess = session_or_page()
        user = sess["user"]
        product = sess["online"].get(pid) or abort(404)
        case = online.resolve_case(product, user, sess["platform"])
        autoplay = request.args.get("autoplay") == "1"

        if case == "included_free_session" or (case == "unlimited_session" and autoplay):  # eligible lesson access
            if request.args.get("from") == "course" and product.get("course_id"):
                _grant(sess, pid, "subscription")
                return redirect(f"/online/{product['course_id']}?lesson={pid}&autoplay=1")
            _grant(sess, pid, "subscription")
            autoplay = True
            case = online.resolve_case(product, user, sess["platform"])

        if product["type"] == "course":
            selected_id = request.args.get("lesson")
            candidate = sess["online"].get(selected_id) if selected_id in product.get("lessons", []) else None
            selected = candidate if candidate and online.in_access(candidate, user) else None
        else:
            selected = product
        lessons = [sess["online"][lid] for lid in product.get("lessons", []) if lid in sess["online"]]

        tariff = sess["tariff"]
        tpromo = pricing.promo_percent(tariff.get("promo"), now(sess))
        currency = user.get("currency", "EUR")
        price_eur = pricing.discounted_eur(tariff["price_eur"], tpromo)
        offer = {
            "price": f"{pricing.money(pricing.convert(price_eur, currency), currency)} per year",
            "old_price": pricing.money(pricing.convert(tariff["price_eur"], currency), currency) if tpromo else None,
            "promo_pct": tpromo,
            "promo_ends_at": (tariff.get("promo") or {}).get("ends_at") if tpromo else None,
        }
        cfg = online.CASES[case]
        start = pricing.parse_dt(product.get("starts_at"))
        text = (cfg["text"] or "").format(
            start=f"{start.day} {start:%b %Y} at {start:%H:%M}" if start else "",
            credits=online.credits_needed(product, user),
            catalog_hours=tariff.get("catalog_hours", ""),
        ) or None
        return render_template(
            "online_pdp.html", p=product, case=case, cfg=cfg, text=text, sess=sess, tariff=tariff,
            offer=offer, lessons=lessons, selected=selected, autoplay=autoplay and selected is not None and online.in_access(selected, user),
            position=int(user.get("playback", {}).get(selected["id"], 0)) if selected else 0,
            pinned=online.pinned_source(case, sess["platform"]), heart=case in online.HEART_CASES,
            in_wishlist=pid in user.get("wishlist", []), play_href=online.play_href(product),
            credits=online.credits_needed(product, user), paid=request.args.get("paid"),
        )

    @app.get("/wishlist")
    def wishlist_page():
        sess = session_or_page()
        catalog = {**sess["seminars"], **sess["online"]}
        items = [catalog[i] for i in sess["user"]["wishlist"] if i in catalog]
        return render_template("wishlist.html", items=items, sess=sess)

    @app.get("/checkout")
    def checkout_page():
        sess = session_or_page()
        raw_qty = request.args.get("qty", "1")
        if not raw_qty.isdecimal():
            raise RuleError("qty must be an integer between 1 and 10")
        q = quote(sess, request.args.get("item"), int(raw_qty), request.args.get("option"),
                  now=now(sess), context=request.args.get("context"))
        cur = sess["user"].get("currency", "EUR")
        return render_template("checkout.html", title=q.title, line=q.line, sess=sess,
                               total=pricing.money(pricing.convert(q.total_eur, cur), cur))

    # ------------------------------------------------------------ JSON API
    def _grant(sess, item_id, grant_access, expires=None):
        if item_id in sess["user"]["access"]:
            return False
        sess["user"]["access"].append(item_id)
        sess["grants"] = [grant for grant in sess["grants"] if grant["item"] != item_id]
        sess["grants"].append({"item": item_id, "grant_access": grant_access})
        if expires:
            sess["user"].setdefault("access_expires", {})[item_id] = expires.isoformat()
        else:
            sess["user"].setdefault("access_expires", {}).pop(item_id, None)
        return True

    @app.post("/api/seminars/<sid_>/register")
    def register(sid_):
        sess = session_or_401()
        sem = sess["seminars"].get(sid_) or abort(404)
        user = sess["user"]
        body = body_json()
        if seminar.tickets_of(user, sem) > 0:
            raise RuleError("already registered", 409)
        if sem.get("status") != "active" or sem.get("sold_out"):
            raise RuleError("seminar is not available", 409)
        if not seminar.membership_eligible(user, sem):
            raise RuleError("membership does not cover this seminar", 403)
        opt = selected_option(sem, body.get("option_id"), membership=True)
        option_id = opt["id"] if opt else None
        sub = user["subscription"]
        if sub["balance"] != "unlimited":
            sub["balance"] = int(sub["balance"]) - 1
        user["seminar_tickets"][sem["id"]] = 1
        sess["grants"].append({"item": sem["id"], "grant_access": "subscription", "option": option_id})
        sess["outbox"]["crm"].append({"type": "workshop_reservation", "item": sem["id"], "option": option_id})
        sess["outbox"]["email"].append({"to": EVENTS_MAILBOX, "subject": f"New registration: {sem['title']}"})
        if sem["id"] in user["wishlist"]:
            user["wishlist"].remove(sem["id"])
        return jsonify(registered=True, option_id=option_id, balance=sub["balance"]), 201

    @app.get("/api/wishlist")
    def wishlist_get():
        return jsonify(items=session_or_401()["user"]["wishlist"])

    @app.post("/api/wishlist")
    def wishlist_add():
        sess = session_or_401()
        item = body_json().get("item_id")
        if not isinstance(item, str) or (item not in sess["seminars"] and item not in sess["online"]):
            raise RuleError("unknown item")
        created = item not in sess["user"]["wishlist"]
        if created:
            sess["user"]["wishlist"].append(item)
        return jsonify(items=sess["user"]["wishlist"]), 201 if created else 200

    @app.delete("/api/wishlist/<item>")
    def wishlist_remove(item):
        sess = session_or_401()
        if item in sess["user"]["wishlist"]:
            sess["user"]["wishlist"].remove(item)
        return "", 204

    @app.post("/api/leads")
    def leads():
        sess = session_or_401()
        body = body_json()
        errors = {}
        if not isinstance(body.get("name"), str) or not body["name"].strip():
            errors["name"] = "Name is required"
        if not isinstance(body.get("email"), str) or not EMAIL_RE.match(body["email"]):
            errors["email"] = "Enter a valid e-mail"
        if body.get("form") not in ("waiting_list", "installments_lead", "membership_lead"):
            errors["form"] = "Unknown form"
        item = body.get("item_id")
        if not isinstance(item, str) or (item not in sess["seminars"] and item not in sess["online"]):
            errors["item_id"] = "Unknown item"
        if set(body) - {"form", "item_id", "name", "email"}:
            errors["_schema"] = "Unknown fields"
        if errors:
            return jsonify(errors=errors), 422
        lead = {k: body[k] for k in ("form", "item_id", "name", "email")}
        sess["outbox"]["leads"].append(lead)
        return jsonify(lead), 201

    @app.post("/api/online/<pid>/access")
    def online_access(pid):
        sess = session_or_401()
        product = sess["online"].get(pid) or abort(404)
        mode = body_json().get("mode")
        user = sess["user"]
        sub = seminar.active_subscription(user)
        if mode not in ("trial_48h", "auto", "credits"):
            raise RuleError("unknown mode")
        if product.get("status") != "active":
            raise RuleError("product is not available", 409)
        if online.in_access(product, user):
            return jsonify(access=True, balance=(sub or {}).get("balance")), 200
        expires = None
        if mode == "trial_48h":
            if "free" not in product.get("access_modes", []) or pid in user.get("historical_access", []):
                raise RuleError("free trial is not available", 403)
            expires = now(sess) + timedelta(hours=48)
        elif mode == "auto":
            if not sub or ("free" not in product.get("access_modes", []) and sub.get("balance") != "unlimited"):
                raise RuleError("membership required", 403)
        else:
            need = online.credits_needed(product, user)
            if not sub or sub.get("balance") == "unlimited" or int(sub["balance"]) < need:
                raise RuleError("not enough lesson credits", 403)
            sub["balance"] = int(sub["balance"]) - need
        _grant(sess, pid, "free" if mode == "trial_48h" else "subscription", expires)
        return jsonify(access=True, balance=(sub or {}).get("balance")), 201

    @app.post("/api/checkout")
    def checkout():
        sess = session_or_401()
        body = body_json()
        key = request.headers.get("Idempotency-Key")
        if key is not None and (not 1 <= len(key) <= 128 or not re.fullmatch(r"[A-Za-z0-9_-]+", key)):
            raise RuleError("invalid Idempotency-Key")
        fingerprint = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        if key and key in sess["idempotency"]:
            previous = sess["idempotency"][key]
            if previous["fingerprint"] != fingerprint:
                raise RuleError("Idempotency-Key already used for another request", 409)
            return jsonify(previous["order"]), 200
        q = quote(sess, body.get("item"), body.get("qty", 1), body.get("option"), now=now(sess), context=body.get("context"))
        user = sess["user"]
        kind, item_id = body["item"].split(":", 1)
        if kind == "tariff":
            t = sess["tariff"]
            user["subscription"] = {"status": "active", "tariff_id": t["id"], "balance": t["balance"], "topics": list(t["topics"])}
        else:
            user["seminar_tickets"][item_id] = user["seminar_tickets"].get(item_id, 0) + q.qty
        order = {"id": uuid.uuid4().hex, "item": body["item"], "qty": q.qty, "option": q.option,
                 "total_eur": q.total_eur, "paid_at": now(sess).isoformat()}
        sess["orders"].append(order)
        if key:
            sess["idempotency"][key] = {"fingerprint": fingerprint, "order": order}
        return jsonify(order), 201

    return app


if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5005, debug=False)
