"""Synthetic QA lab scenarios with independent expected outcomes."""
import pytest

from tests.support.cases import seminar_case

pytestmark = pytest.mark.api


class TestWishlist:
    def test_add_is_idempotent(self, seeded):
        client = seeded(seminar_case('ticket_only'))

        first, second = client.add_to_wishlist("sem-1"), client.add_to_wishlist("sem-1")

        assert (first.status_code, second.status_code) == (201, 200)
        assert client.wishlist().json() == {"items": ["sem-1"]}

    def test_unknown_item_is_rejected(self, seeded):
        r = seeded(seminar_case('ticket_only')).add_to_wishlist("ghost")
        assert r.status_code == 422

    def test_remove(self, seeded):
        client = seeded(seminar_case('ticket_only', user_overrides={"wishlist": ["sem-1"]}))

        assert client.remove_from_wishlist("sem-1").status_code == 204
        assert client.wishlist().json() == {"items": []}


class TestLeads:
    VALID = {"form": "waiting_list", "item_id": "sem-1", "name": "Alex Tester", "email": "alex@example.test"}

    def test_valid_lead_is_stored(self, seeded):
        client = seeded(seminar_case('full'))

        r = client.lead(**self.VALID)

        assert r.status_code == 201
        assert client.state()["outbox"]["leads"] == [self.VALID]

    @pytest.mark.parametrize(
        "patch, field",
        [
            pytest.param({"name": ""}, "name", id="empty-name"),
            pytest.param({"name": "   "}, "name", id="blank-name"),
            pytest.param({"email": "alex"}, "email", id="email-without-at"),
            pytest.param({"email": "alex@test"}, "email", id="email-without-domain-zone"),
            pytest.param({"email": "a b@test.io"}, "email", id="email-with-space"),
            pytest.param({"form": "newsletter"}, "form", id="unknown-form"),
        ],
    )
    def test_invalid_lead_returns_422_with_field_error(self, seeded, patch, field):
        client = seeded(seminar_case('full'))

        r = client.lead(**{**self.VALID, **patch})

        assert r.status_code == 422
        assert field in r.json()["errors"]
        assert client.state()["outbox"]["leads"] == []
