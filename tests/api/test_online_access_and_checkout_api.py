"""Synthetic QA lab scenarios with independent expected outcomes."""
import pytest

from tests.support.builders import subscription
from tests.support.cases import online_case, seminar_case

pytestmark = pytest.mark.api


def seeded_online(seeded, case):
    sc, product_id = online_case(case)
    return seeded(sc), product_id


class TestOnlineAccess:
    def test_credits_mode_charges_one_credit_per_course_lesson(self, seeded):
        client, pid = seeded_online(seeded, 'credit_offer')  # balance 5, course with 2 lessons

        r = client.online_access(pid, "credits")

        assert r.status_code == 201
        assert r.json()["balance"] == 3

    def test_lesson_costs_one_credit(self, seeded):
        sc, _ = online_case('credit_offer')
        client = seeded(sc)
        assert client.online_access("lesson-1", "credits").json()["balance"] == 4

    def test_not_enough_credits_returns_403(self, seeded):
        sc, pid = online_case('credit_offer')
        sc.user["subscription"] = subscription(balance=1)
        client = seeded(sc)

        assert client.online_access(pid, "credits").status_code == 403
        assert client.state()["user"]["subscription"]["balance"] == 1

    def test_trial_48h_only_for_free_content(self, seeded):
        client, pid = seeded_online(seeded, 'web_upgrade')
        assert client.online_access(pid, "trial_48h").status_code == 403

    def test_trial_48h_grants_free_access(self, seeded):
        client, pid = seeded_online(seeded, 'trial_offer_web')
        assert client.online_access(pid, "trial_48h").status_code == 201
        assert client.state()["grants"] == [{"item": pid, "grant_access": "free"}]

    def test_auto_access_requires_membership(self, seeded):
        client, pid = seeded_online(seeded, 'trial_offer_web')
        assert client.online_access(pid, "auto").status_code == 403

    def test_unknown_mode_returns_422(self, seeded):
        client, pid = seeded_online(seeded, 'trial_offer_web')
        assert client.online_access(pid, "forever").status_code == 422


class TestCheckout:
    def test_paying_for_tariff_activates_membership(self, seeded):
        client = seeded(seminar_case('dual_offer'))

        r = client.checkout("tariff:pro")

        assert r.status_code == 201
        sub = client.state()["user"]["subscription"]
        assert sub["status"] == "active" and sub["balance"] == 12

    def test_paying_for_tickets_adds_them_to_user(self, seeded):
        client = seeded(seminar_case('ticket_only', user_overrides={"seminar_tickets": {"sem-1": 1}}))

        client.checkout("seminar:sem-1", qty=2)

        assert client.state()["user"]["seminar_tickets"] == {"sem-1": 3}

    def test_unknown_item_returns_422(self, seeded):
        assert seeded(seminar_case('ticket_only')).checkout("seminar:ghost").status_code == 422

    @pytest.mark.parametrize("case", ['archived', 'full'])
    def test_checkout_rejects_seminar_that_is_not_on_sale(self, seeded, case):
        client = seeded(seminar_case(case))

        r = client.checkout("seminar:sem-1")

        assert r.status_code == 409
        assert client.state()["user"]["seminar_tickets"] == {}
