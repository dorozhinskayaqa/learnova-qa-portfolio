"""Synthetic QA lab scenarios with independent expected outcomes."""
from datetime import timedelta

import pytest
from playwright.sync_api import Page, expect

from tests.pages.seminar_pdp import SeminarPdp
from tests.support.builders import option, promo
from tests.support.cases import seminar_case

pytestmark = pytest.mark.seminar


def ticket_panel(page, scenario, **kw):
    scenario(seminar_case('ticket_only', **kw), page)
    return SeminarPdp(page).open().panel("ticket")


def subscription_panel(page, scenario, **kw):
    scenario(seminar_case('plan_offer', **kw), page)
    return SeminarPdp(page).open().panel("subscription")


# ------------------------------------------------------------------ subscription tab
class TestSubscriptionTab:
    def test_price_per_year(self, page: Page, scenario):
        panel = subscription_panel(page, scenario)
        expect(panel.get_by_test_id("price")).to_have_text("€990 per year")
        expect(panel.get_by_test_id("old-price")).to_have_count(0)

    def test_promotional_price_of_tariff(self, page: Page, scenario):
        panel = subscription_panel(page, scenario, tariff_overrides={"promo": promo(20)})
        expect(panel.get_by_test_id("price")).to_have_text("€792 per year")
        expect(panel.get_by_test_id("old-price")).to_have_text("€990")

    def test_expired_promotion_is_ignored(self, page: Page, scenario):
        panel = subscription_panel(page, scenario,
                                   tariff_overrides={"promo": promo(20, ends_in=timedelta(seconds=-1))})
        expect(panel.get_by_test_id("price")).to_have_text("€990 per year")

    def test_details_list_only_block_attributes_with_real_values(self, page: Page, scenario):
        """'false' / 'null' values and pop-up-only attributes are not shown."""
        panel = subscription_panel(page, scenario)
        details = panel.get_by_test_id("details")
        expect(details.get_by_role("heading")).to_have_text("What's included in Studio")
        expect(details.get_by_role("listitem")).to_have_text(
            ["Ticket of this event", "Online courses: Unlimited", "Priority support"])

    def test_details_mention_standard_option_when_event_has_options(self, page: Page, scenario):
        panel = subscription_panel(page, scenario, seminar_overrides={
            "options": [option("core"), option("plus", "Plus")]})
        expect(panel.get_by_role("listitem").first).to_have_text("Ticket of this event - Core option")

    def test_installments_for_tariff(self, page: Page, scenario):
        panel = subscription_panel(page, scenario)  # 990 / 12 = 82.5 -> 83
        expect(panel.get_by_test_id("installments")).to_have_text("Installments from €83 per month")


# ------------------------------------------------------------------ ticket tab
class TestTicketTab:
    @pytest.mark.parametrize("currency, expected", [("EUR", "€500 per ticket"), ("USD", "$550 per ticket")])
    def test_price_in_user_currency(self, page: Page, scenario, currency, expected):
        panel = ticket_panel(page, scenario, user_overrides={"currency": currency})
        expect(panel.get_by_test_id("price")).to_have_text(expected)

    @pytest.mark.parametrize(
        "promo_pct, personal_pct, expected",
        [
            pytest.param(20, 0, "€400 per ticket", id="promo-only"),
            pytest.param(0, 10, "€450 per ticket", id="personal-only"),
            pytest.param(20, 10, "€400 per ticket", id="promo-wins"),
            pytest.param(10, 30, "€350 per ticket", id="personal-wins"),
        ],
    )
    def test_discounts_do_not_stack_bigger_one_wins(self, page: Page, scenario, promo_pct, personal_pct, expected):
        panel = ticket_panel(page, scenario,
                             seminar_overrides={"promo": promo(promo_pct) if promo_pct else None},
                             user_overrides={"personal_discount": personal_pct})
        expect(panel.get_by_test_id("price")).to_have_text(expected)
        expect(panel.get_by_test_id("old-price")).to_have_text("€500")

    @pytest.mark.parametrize(
        "price, months, expected",
        [
            pytest.param(500, 10, "€50", id="exact"),
            pytest.param(504, 10, "€50", id="50.4-rounds-down"),
            pytest.param(505, 10, "€51", id="50.5-rounds-up"),
            pytest.param(1000, 3, "€333", id="333.33"),
        ],
    )
    def test_installments_sum_is_base_price_divided_by_period(self, page: Page, scenario, price, months, expected):
        panel = ticket_panel(page, scenario, seminar_overrides={
            "price_eur": price, "installments": {"available": True, "months": months}})
        expect(panel.get_by_test_id("installments")).to_have_text(f"Installments from {expected} per month")

    def test_installments_use_base_price_even_with_promotion(self, page: Page, scenario):
        panel = ticket_panel(page, scenario, seminar_overrides={"promo": promo(50)})
        expect(panel.get_by_test_id("installments")).to_have_text("Installments from €50 per month")

    @pytest.mark.parametrize(
        "overrides",
        [
            pytest.param({"organizer": "partner"}, id="organizer-is-not-learnova"),
            pytest.param({"installments": {"available": False, "months": 10}}, id="installments-not-available"),
        ],
    )
    def test_installments_hidden(self, page: Page, scenario, overrides):
        panel = ticket_panel(page, scenario, seminar_overrides=overrides)
        expect(panel.get_by_test_id("installments")).to_have_count(0)

    def test_installments_link_opens_lead_form(self, page: Page, scenario):
        session = scenario(seminar_case('ticket_only'), page)
        pdp = SeminarPdp(page).open()

        pdp.panel("ticket").get_by_test_id("installments").click()
        popup = pdp.dialog("Pay in installments")
        popup.get_by_label("Name").fill("Alex Tester")
        popup.get_by_label("E-mail").fill("alex@example.test")
        popup.get_by_role("button", name="Send").click()

        expect(popup.get_by_text("Thank you!")).to_be_visible()
        assert session.state()["outbox"]["leads"][0]["form"] == "installments_lead"

    def test_details_show_workshop_hours_and_language(self, page: Page, scenario):
        panel = ticket_panel(page, scenario)
        expect(panel.get_by_test_id("details").get_by_role("listitem")).to_have_text(
            ["12 workshop hours", "Language: English"])

    def test_details_without_workshop_hours(self, page: Page, scenario):
        panel = ticket_panel(page, scenario, seminar_overrides={"workshop_hours": None, "language": "German"})
        expect(panel.get_by_test_id("details").get_by_role("listitem")).to_have_text(["Language: German"])


# ------------------------------------------------------------------ bonus points
class TestBonusPoints:
    def test_positive_balance_is_offered_for_spending(self, page: Page, scenario):
        scenario(seminar_case('dual_offer', user_overrides={"bonus_points": 120}), page)
        pdp = SeminarPdp(page).open()

        expect(pdp.panel("subscription").get_by_test_id("bonus")).to_have_text(
            "120 bonus points to spend on Pass purchase!")
        pdp.tab("Single workshop").click()
        expect(pdp.panel("ticket").get_by_test_id("bonus")).to_have_text("120 bonus points to spend on this event")

    @pytest.mark.parametrize(
        "seminar_kw, user_kw, expected",
        [
            pytest.param({}, {}, "+ 15 bonus points (≈€15) for this purchase", id="3%-of-500"),
            pytest.param({"promo": promo(20)}, {}, "+ 12 bonus points (≈€12) for this purchase", id="from-current-price"),
            pytest.param({"price_eur": 510}, {}, "+ 15 bonus points (≈€15) for this purchase", id="15.3-rounds-down"),
            pytest.param({}, {"currency": "USD"}, "+ 15 bonus points (≈$17) for this purchase", id="value-in-usd"),
        ],
    )
    def test_zero_balance_shows_points_earned_for_purchase(self, page: Page, scenario, seminar_kw, user_kw, expected):
        panel = ticket_panel(page, scenario, seminar_overrides=seminar_kw, user_overrides=user_kw)
        expect(panel.get_by_test_id("bonus")).to_have_text(expected)
