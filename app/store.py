"""SQLite-backed demo sessions and relational ledgers.

A transaction commits session data, tickets, grants, orders and outbox together.
Catalog/user configuration lives in JSON; ledger rows are authoritative SQL.
"""
from __future__ import annotations

import copy
import json
import sqlite3
import threading
import time
import uuid
from contextlib import contextmanager, closing
from pathlib import Path

DEFAULT_TARIFF = {
    "id": "pro",
    "name": "Studio",
    "price_eur": 990,
    "promo": None,
    "installments": {"available": True, "months": 12},
    "catalog_hours": "120+",
    "balance": 12,
    "topics": ["analytics", "design", "writing"],
    "attributes": [
        {"label": "Online courses", "value": "Unlimited", "display": "block"},
        {"label": "Priority support", "value": True, "display": "both"},
        {"label": "Private mentoring", "value": False, "display": "block"},
        {"label": "Exclusive webinars", "value": None, "display": "both"},
        {"label": "Members lounge", "value": "Yes", "display": "popup"},
    ],
}

DEFAULT_USER = {
    "name": "Alex Tester",
    "currency": "EUR",
    "bonus_points": 0,
    "personal_discount": 0,
    "subscription": None,
    "seminar_tickets": {},
    "wishlist": [],
    "access": [],
    "historical_access": [],
    "playback": {},
}


SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions (
    sid TEXT PRIMARY KEY, payload TEXT NOT NULL,
    created_at REAL NOT NULL, expires_at REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS tickets (
    sid TEXT NOT NULL REFERENCES sessions(sid) ON DELETE CASCADE,
    item TEXT NOT NULL, qty INTEGER NOT NULL CHECK(qty >= 0),
    PRIMARY KEY(sid, item)
);
CREATE TABLE IF NOT EXISTS grants (
    sid TEXT NOT NULL REFERENCES sessions(sid) ON DELETE CASCADE,
    seq INTEGER NOT NULL, item TEXT NOT NULL, payload TEXT NOT NULL,
    PRIMARY KEY(sid, seq), UNIQUE(sid, item)
);
CREATE TABLE IF NOT EXISTS orders (
    sid TEXT NOT NULL REFERENCES sessions(sid) ON DELETE CASCADE,
    id TEXT NOT NULL, item TEXT NOT NULL,
    qty INTEGER NOT NULL CHECK(qty BETWEEN 1 AND 10),
    payload TEXT NOT NULL, PRIMARY KEY(sid, id)
);
CREATE TABLE IF NOT EXISTS outbox (
    sid TEXT NOT NULL REFERENCES sessions(sid) ON DELETE CASCADE,
    channel TEXT NOT NULL, seq INTEGER NOT NULL, payload TEXT NOT NULL,
    PRIMARY KEY(sid, channel, seq)
);
CREATE INDEX IF NOT EXISTS sessions_expiry ON sessions(expires_at);
"""


class Store:
    def __init__(self, path=None, *, ttl=7 * 86400, max_sessions=2000, clock=time.time):
        self.path = str(path) if path else f"file:learnova-{uuid.uuid4().hex}?mode=memory&cache=shared"
        self.uri = self.path.startswith("file:")
        if path and not self.uri:
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.ttl, self.max_sessions, self.clock = ttl, max_sessions, clock
        self._lock = threading.RLock()
        self._anchor = self.connect()
        self._anchor.executescript(SCHEMA)
        self._anchor.commit()

    def connect(self):
        conn = sqlite3.connect(self.path, uri=self.uri, timeout=15, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA busy_timeout=15000")
        return conn

    def close(self):
        self._anchor.close()

    def _load(self, conn, sid):
        row = conn.execute("SELECT payload FROM sessions WHERE sid=? AND expires_at>?", (sid, self.clock())).fetchone()
        if row is None:
            return None
        data = json.loads(row["payload"])
        data["user"]["seminar_tickets"] = {r["item"]: r["qty"] for r in conn.execute("SELECT item,qty FROM tickets WHERE sid=?", (sid,))}
        data["grants"] = [json.loads(r[0]) for r in conn.execute("SELECT payload FROM grants WHERE sid=? ORDER BY seq", (sid,))]
        data["orders"] = [json.loads(r[0]) for r in conn.execute("SELECT payload FROM orders WHERE sid=? ORDER BY rowid", (sid,))]
        data["outbox"] = {k: [] for k in ("crm", "email", "leads")}
        for r in conn.execute("SELECT channel,payload FROM outbox WHERE sid=? ORDER BY seq", (sid,)):
            data["outbox"][r["channel"]].append(json.loads(r["payload"]))
        return data

    def _save(self, conn, sid, data):
        payload = copy.deepcopy(data)
        tickets = payload["user"].pop("seminar_tickets")
        grants, orders, outbox = (payload.pop(k) for k in ("grants", "orders", "outbox"))
        conn.execute("UPDATE sessions SET payload=? WHERE sid=?", (json.dumps(payload), sid))
        for table in ("tickets", "grants", "orders", "outbox"):
            conn.execute(f"DELETE FROM {table} WHERE sid=?", (sid,))
        conn.executemany("INSERT INTO tickets VALUES(?,?,?)", [(sid, item, qty) for item, qty in tickets.items()])
        conn.executemany("INSERT INTO grants VALUES(?,?,?,?)", [(sid, n, g["item"], json.dumps(g)) for n, g in enumerate(grants)])
        conn.executemany("INSERT INTO orders VALUES(?,?,?,?,?)", [(sid, o["id"], o["item"], o["qty"], json.dumps(o)) for o in orders])
        conn.executemany("INSERT INTO outbox VALUES(?,?,?,?)", [(sid, channel, n, json.dumps(event)) for channel, events in outbox.items() for n, event in enumerate(events)])

    def create(self, scenario):
        sid, now = uuid.uuid4().hex, self.clock()
        data = {
            "platform": scenario.get("platform", "site"),
            "user": {**copy.deepcopy(DEFAULT_USER), **copy.deepcopy(scenario.get("user", {}))},
            "tariff": {**copy.deepcopy(DEFAULT_TARIFF), **copy.deepcopy(scenario.get("tariff", {}))},
            "seminars": {s["id"]: copy.deepcopy(s) for s in scenario.get("seminars", [])},
            "online": {p["id"]: copy.deepcopy(p) for p in scenario.get("online", [])},
            "grants": [], "orders": [], "outbox": {"crm": [], "email": [], "leads": []},
            "idempotency": {}, "now": scenario.get("now"),
        }
        with self._lock, closing(self.connect()) as conn, conn:
            conn.execute("BEGIN IMMEDIATE")
            conn.execute("DELETE FROM sessions WHERE expires_at<=?", (now,))
            conn.execute("DELETE FROM sessions WHERE sid IN (SELECT sid FROM sessions ORDER BY created_at LIMIT MAX(0, (SELECT COUNT(*) FROM sessions)-?+1))", (self.max_sessions,))
            conn.execute("INSERT INTO sessions VALUES(?,?,?,?)", (sid, "{}", now, now + self.ttl))
            self._save(conn, sid, data)
        return sid

    def get(self, sid):
        with self._lock, closing(self.connect()) as conn:
            return self._load(conn, sid or "")

    @contextmanager
    def transaction(self, sid):
        with self._lock:
            conn = self.connect()
            try:
                conn.execute("BEGIN IMMEDIATE")
                data = self._load(conn, sid)
                baseline = copy.deepcopy(data)
                yield data
                if data is not None and data != baseline:
                    self._save(conn, sid, data)
                conn.commit()
            except BaseException:
                conn.rollback()
                raise
            finally:
                conn.close()
