"""Synthetic QA lab scenarios with independent expected outcomes."""
import re

import pytest
from playwright.sync_api import Page, expect

from tests.pages.catalog import CatalogPage
from tests.pages.seminar_pdp import SeminarPdp
from tests.support.builders import option, subscription
from tests.support.cases import seminar_case

pytestmark = pytest.mark.seminar


def open_case(page: Page, scenario, case: str, **kw) -> SeminarPdp:
    scenario(seminar_case(case, **kw), page)
    return SeminarPdp(page).open()


@pytest.mark.smoke
def test_archived_out_of_sale_shows_archived_status_and_catalog_link(page: Page, scenario):
    pdp = open_case(page, scenario, 'archived')

    expect(pdp.status).to_have_text("Archived")
    expect(pdp.text).to_have_text("Booking has closed. Browse the workshop collection for another date.")
    expect(pdp.price_block.get_by_role("button")).to_have_text(["Go to catalog"])


def test_archived_go_to_catalog_opens_in_person_catalog_with_same_category(page: Page, scenario):
    pdp = open_case(page, scenario, 'archived')

    pdp.control("Go to catalog").click()

    expect(page).to_have_url(re.compile(r"/catalog/in-person\?category=analytics$"))
    expect(CatalogPage(page).active_filter).to_have_text("Category: analytics")


@pytest.mark.smoke
def test_full_sold_out_shows_waiting_list_and_wishlist(page: Page, scenario):
    pdp = open_case(page, scenario, 'full')

    expect(pdp.status).to_have_text("Sold out")
    expect(pdp.text).to_have_text(
        "Leave your details to hear about a newly released seat.")
    expect(pdp.control("Join the waiting list")).to_be_visible()
    expect(pdp.to_wishlist).to_be_visible()
    expect(pdp.tickets).to_have_count(0)


def test_full_sold_out_shows_tickets_the_user_already_has(page: Page, scenario):
    pdp = open_case(page, scenario, 'full', user_overrides={"seminar_tickets": {"sem-1": 1}})

    expect(pdp.status).to_have_text("Sold out")
    expect(pdp.tickets).to_have_text("You have 1 ticket")


def test_enrolled_member_only_subscription_only_seminar_in_access_shows_registered_status(page: Page, scenario):
    pdp = open_case(page, scenario, 'enrolled_member_only')

    expect(pdp.status).to_have_text("Seat reserved")
    expect(pdp.tickets).to_have_text("You have 2 tickets")
    expect(pdp.price_block.get_by_role("button")).to_have_count(0)


def test_enrolled_paid_workshop_shows_ticket_offer_and_reservations(page: Page, scenario):
    pdp = open_case(page, scenario, 'enrolled_paid')

    expect(pdp.tickets).to_have_text("You have 2 tickets")
    expect(pdp.tabs).to_have_count(0)
    expect(pdp.panel("ticket").get_by_test_id("price")).to_have_text("€500 per ticket")
    expect(pdp.control("Buy now")).to_be_visible()


@pytest.mark.smoke
def test_ticket_only_paid_only_seminar_shows_only_ticket_tab_body(page: Page, scenario):
    pdp = open_case(page, scenario, 'ticket_only')

    expect(pdp.tabs).to_have_count(0)
    expect(pdp.panel("subscription")).to_have_count(0)
    ticket = pdp.panel("ticket")
    expect(ticket.get_by_test_id("price")).to_have_text("€500 per ticket")
    expect(ticket.get_by_label("Number of tickets")).to_have_value("1")
    expect(pdp.control("Buy now")).to_be_visible()
    expect(pdp.to_wishlist).to_be_visible()


def test_ticket_only_applies_to_member_when_seminar_is_paid_only(page: Page, scenario):
    """A Pass cannot be used for a seminar that is sold only for money."""
    pdp = open_case(page, scenario, 'ticket_only', user_overrides={"subscription": subscription(balance=5)})

    expect(pdp.control("Reserve seat")).to_have_count(0)
    expect(pdp.control("Buy now")).to_be_visible()


@pytest.mark.smoke
def test_member_eligible_member_can_register_with_membership(page: Page, scenario):
    pdp = open_case(page, scenario, 'member_eligible')

    expect(pdp.old_price).to_have_text("€500")
    expect(pdp.text).to_have_text("Use a Pass credit to reserve your seat.")
    expect(pdp.control("Reserve seat")).to_have_attribute("data-variant", "primary")
    expect(pdp.to_wishlist).to_be_visible()


def test_member_eligible_text_mentions_standard_option_when_event_has_options(page: Page, scenario):
    pdp = open_case(page, scenario, 'member_eligible', seminar_overrides={
        "options": [option("core"), option("plus", "Plus", price_eur=800)]})

    expect(pdp.text).to_have_text("Use a Pass credit for the Core ticket.")


@pytest.mark.parametrize(
    "membership, expected",
    [
        pytest.param(subscription(balance=1), 'member_eligible', id="balance-1"),
        pytest.param(subscription(balance="unlimited"), 'member_eligible', id="unlimited"),
        pytest.param(subscription(balance=3, status="renewal_window"), 'member_eligible', id="grace-period-is-active"),
        pytest.param(subscription(balance=0), 'dual_offer', id="balance-0"),
        pytest.param(subscription(balance=3, topics=["design"]), 'dual_offer', id="country-not-in-tariff"),
        pytest.param(subscription(balance=3, status="expired"), 'dual_offer', id="expired"),
    ],
)
def test_member_eligible_boundaries_of_membership_eligibility(page: Page, scenario, membership, expected):
    pdp = open_case(page, scenario, 'dual_offer', user_overrides={"subscription": membership})

    if expected == 'member_eligible':
        expect(pdp.control("Reserve seat")).to_be_visible()
        expect(pdp.tabs).to_have_count(0)
    else:
        expect(pdp.control("Reserve seat")).to_have_count(0)
        expect(pdp.tabs).to_have_count(2)


def test_plan_offer_subscription_only_seminar_on_site_shows_subscription_tab_body(page: Page, scenario):
    pdp = open_case(page, scenario, 'plan_offer')

    expect(pdp.text).to_have_text("Explore the workshop collection with a Pass.")
    expect(pdp.tabs).to_have_count(0)
    expect(pdp.panel("ticket")).to_have_count(0)
    expect(pdp.panel("subscription").get_by_test_id("price")).to_have_text("€990 per year")
    expect(pdp.control("Choose Studio Pass")).to_be_visible()


def test_app_plan_notice_subscription_only_seminar_in_app_explains_membership_is_not_sold_in_app(page: Page, scenario):
    pdp = open_case(page, scenario, 'app_plan_notice')

    expect(pdp.status).to_have_text("A Studio Pass includes this workshop.")
    expect(pdp.text).to_have_text("Pass purchases are available in the web checkout.")
    expect(pdp.price_block.get_by_role("button")).to_have_count(0)


@pytest.mark.smoke
def test_dual_offer_site_shows_two_tabs_subscription_first(page: Page, scenario):
    pdp = open_case(page, scenario, 'dual_offer')

    expect(pdp.tabs).to_have_text(["Studio Pass", "Single workshop"])
    expect(pdp.tab("Studio Pass")).to_have_attribute("aria-selected", "true")
    expect(pdp.panel("subscription")).to_be_visible()
    expect(pdp.panel("ticket")).to_be_hidden()

    pdp.tab("Single workshop").click()

    expect(pdp.panel("ticket")).to_be_visible()
    expect(pdp.panel("subscription")).to_be_hidden()
    expect(pdp.control("Buy now")).to_be_visible()


def test_app_ticket_offer_has_no_plan_tab(page: Page, scenario):
    pdp = open_case(page, scenario, 'app_ticket')

    expect(pdp.tabs).to_have_count(0)
    expect(pdp.panel("subscription")).to_have_count(0)
    expect(pdp.panel("ticket").get_by_test_id("price")).to_have_text("€500 per ticket")
    expect(pdp.control("Buy now")).to_be_visible()
