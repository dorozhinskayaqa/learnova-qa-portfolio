"""Synthetic QA lab scenarios with independent expected outcomes."""
import re

import pytest
from playwright.sync_api import Page, expect

from tests.pages.checkout import CheckoutPage
from tests.pages.seminar_pdp import SeminarPdp
from tests.support.cases import seminar_case

pytestmark = pytest.mark.seminar


def test_full_join_waiting_list_opens_lead_form_and_sends_lead(page: Page, scenario):
    session = scenario(seminar_case('full'), page)
    pdp = SeminarPdp(page).open()

    pdp.control("Join the waiting list").click()
    popup = pdp.dialog("Join the waiting list")
    expect(popup).to_be_visible()

    popup.get_by_role("button", name="Send").click()
    expect(popup.get_by_text("Name is required")).to_be_visible()
    expect(popup.get_by_text("Enter a valid e-mail")).to_be_visible()

    popup.get_by_label("Name").fill("Alex Tester")
    popup.get_by_label("E-mail").fill("alex@example.test")
    popup.get_by_role("button", name="Send").click()

    expect(popup.get_by_text("Thank you! We will contact you soon.")).to_be_visible()
    assert session.state()["outbox"]["leads"] == [
        {"form": "waiting_list", "item_id": "sem-1", "name": "Alex Tester", "email": "alex@example.test"}
    ]


@pytest.mark.parametrize("case", ['full', 'ticket_only', 'member_eligible'])
def test_to_wishlist_turns_into_in_wishlist_link(page: Page, scenario, case):
    session = scenario(seminar_case(case), page)
    pdp = SeminarPdp(page).open()

    pdp.to_wishlist.click()

    expect(pdp.in_wishlist).to_be_visible()
    expect(pdp.in_wishlist).to_have_attribute("data-variant", "danger-plain")
    expect(pdp.to_wishlist).to_have_count(0)
    assert session.state()["user"]["wishlist"] == ["sem-1"]


def test_in_wishlist_leads_to_wishlist_page(page: Page, scenario):
    scenario(seminar_case('ticket_only', user_overrides={"wishlist": ["sem-1"]}), page)
    pdp = SeminarPdp(page).open()

    pdp.in_wishlist.click()

    expect(page).to_have_url(re.compile(r"/wishlist$"))
    expect(page.get_by_role("list", name="Wishlist items")).to_contain_text("Visual Reports Workshop")


@pytest.mark.smoke
def test_buy_now_sends_selected_quantity_to_checkout(page: Page, scenario):
    session = scenario(seminar_case('ticket_only'), page)
    pdp = SeminarPdp(page).open()

    pdp.price_block.get_by_role("button", name="Increase tickets").click()
    pdp.price_block.get_by_role("button", name="Increase tickets").click()
    expect(pdp.ticket_quantity()).to_have_value("3")
    pdp.control("Buy now").click()

    checkout = CheckoutPage(page)
    expect(page).to_have_url(re.compile(r"/checkout\?item=seminar:sem-1&qty=3$"))
    expect(checkout.line).to_have_text("3 tickets")
    expect(checkout.total).to_have_text("Total: €1,500")

    checkout.pay()
    expect(page.get_by_test_id("order-success")).to_be_visible()
    assert session.state()["user"]["seminar_tickets"] == {"sem-1": 3}


@pytest.mark.parametrize(
    "clicks, expected",
    [pytest.param(["Decrease tickets"], "1", id="min-is-1"),
     pytest.param(["Increase tickets"] * 12, "10", id="max-is-10")],
)
def test_ticket_counter_limits(page: Page, scenario, clicks, expected):
    scenario(seminar_case('ticket_only'), page)
    pdp = SeminarPdp(page).open()

    for name in clicks:
        pdp.price_block.get_by_role("button", name=name).click()

    expect(pdp.ticket_quantity()).to_have_value(expected)


@pytest.mark.smoke
def test_get_with_tariff_pays_for_membership_and_shows_confirmation(page: Page, scenario):
    """demo state9 -> pay for the tariff -> back on the PDP the user can register with Pass (demo state6)."""
    session = scenario(seminar_case('dual_offer'), page)
    pdp = SeminarPdp(page).open()

    pdp.control("Choose Studio Pass").click()
    checkout = CheckoutPage(page)
    expect(checkout.item).to_have_text("Studio Pass")
    expect(checkout.total).to_have_text("Total: €990")
    checkout.pay()

    expect(page).to_have_url(re.compile(r"/seminars/sem-1\?paid=tariff$"))
    expect(pdp.dialog("Studio Pass ready")).to_be_visible()
    pdp.dialog("Studio Pass ready").get_by_role("button", name="Close").click()
    expect(pdp.control("Reserve seat")).to_be_visible()
    assert session.state()["user"]["subscription"]["status"] == "active"
