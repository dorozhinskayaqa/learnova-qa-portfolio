"""Guard the synthetic workload against legitimate business rejections."""
import pytest

from load import data

pytestmark = pytest.mark.unit


def test_load_member_covers_every_candidate_workshop_topic():
    payload = data.member()
    covered = set(payload["user"]["subscription"]["topics"])
    catalog = {s["id"]: s for s in payload["seminars"]}
    assert data.REGISTRABLE
    for item in data.REGISTRABLE:
        sem = catalog[item]
        assert sem["category"] in covered
        assert sem["status"] == "active" and not sem["sold_out"]
        assert "subscription" in sem["access_modes"]


def test_paid_workload_cannot_preempt_member_reservations():
    assert data.PAID_ONLY
    assert set(data.PAID_ONLY).isdisjoint(data.REGISTRABLE)


def test_workload_targets_exist_in_every_seeded_catalog():
    for payload in (data.visitor(), data.member()):
        assert set(data.SEMINAR_IDS) <= {s["id"] for s in payload["seminars"]}
        assert set(data.ONLINE_IDS) <= {p["id"] for p in payload["online"]}
