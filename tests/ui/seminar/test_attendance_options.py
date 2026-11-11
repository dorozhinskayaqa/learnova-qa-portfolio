"""Synthetic QA lab scenarios with independent expected outcomes."""
import re

import pytest
from playwright.sync_api import Page, expect

from tests.pages.checkout import CheckoutPage
from tests.pages.seminar_pdp import SeminarPdp
from tests.support.builders import option
from tests.support.cases import seminar_case

pytestmark = pytest.mark.seminar

THREE_OPTIONS = [option("core", price_eur=500), option("plus", "Plus", price_eur=800),
                 option("online", "Online stream", status="inactive", price_eur=200)]

MAIN_CONTROL = {'enrolled_paid': "Buy now", 'ticket_only': "Buy now", 'member_eligible': "Reserve seat", 'plan_offer': "Choose Studio Pass",
                'dual_offer': "Choose Studio Pass", 'app_ticket': "Buy now"}


@pytest.mark.parametrize("case", list(MAIN_CONTROL))
def test_main_control_opens_option_popup_with_active_options_only(page: Page, scenario, case):
    scenario(seminar_case(case, seminar_overrides={"options": THREE_OPTIONS}), page)
    pdp = SeminarPdp(page).open()

    pdp.control(MAIN_CONTROL[case]).click()

    popup = pdp.options_popup
    expect(popup).to_be_visible()
    expect(popup.get_by_role("radio")).to_have_count(2)
    expect(popup.get_by_label("Core")).to_be_checked()
    expect(popup.get_by_label("Plus")).to_be_visible()
    expect(popup.get_by_label("Online stream")).to_have_count(0)
    # the pop-up control performs the original action, so it carries the same label
    expect(popup.get_by_role("button", name=MAIN_CONTROL[case], exact=True)).to_be_visible()


def test_dual_offer_ticket_tab_control_also_opens_option_popup(page: Page, scenario):
    scenario(seminar_case('dual_offer', seminar_overrides={"options": THREE_OPTIONS}), page)
    pdp = SeminarPdp(page).open()

    pdp.tab("Single workshop").click()
    pdp.control("Buy now").click()

    expect(pdp.options_popup).to_be_visible()


@pytest.mark.parametrize("case", ['archived', 'full'])
def test_controls_of_cases_without_options_flow_never_open_popup(page: Page, scenario, case):
    scenario(seminar_case(case, seminar_overrides={"options": THREE_OPTIONS}), page)
    pdp = SeminarPdp(page).open()

    name = {'archived': "Go to catalog", 'full': "Join the waiting list"}[case]
    pdp.control(name).click()

    expect(pdp.options_popup).to_be_hidden()


def test_single_active_option_skips_popup(page: Page, scenario):
    one_active = [option("core"), option("plus", "Plus", status="inactive")]
    scenario(seminar_case('ticket_only', seminar_overrides={"options": one_active}), page)
    pdp = SeminarPdp(page).open()

    pdp.control("Buy now").click()

    expect(page).to_have_url(re.compile(r"/checkout\?item=seminar:sem-1&qty=1$"))


@pytest.mark.smoke
def test_chosen_option_is_passed_to_checkout(page: Page, scenario):
    scenario(seminar_case('ticket_only', seminar_overrides={"options": THREE_OPTIONS}), page)
    pdp = SeminarPdp(page).open()

    pdp.control("Buy now").click()
    pdp.choose_option("Plus")
    pdp.options_popup.get_by_role("button", name="Buy now").click()

    expect(page).to_have_url(re.compile(r"option=plus"))
    checkout = CheckoutPage(page)
    expect(checkout.item).to_have_text("Visual Reports Workshop - Plus option")
    expect(checkout.total).to_have_text("Total: €800")


def test_membership_registration_only_allows_included_standard_option(page: Page, scenario):
    session = scenario(seminar_case('member_eligible', seminar_overrides={"options": THREE_OPTIONS}), page)
    pdp = SeminarPdp(page).open()

    pdp.control("Reserve seat").click()
    expect(pdp.options_popup.get_by_label("Plus")).to_be_disabled()
    pdp.choose_option("Core")
    pdp.options_popup.get_by_role("button", name="Reserve seat").click()

    expect(pdp.dialog("Seat reserved")).to_be_visible()
    grant = session.state()["grants"][0]
    assert grant == {"item": "sem-1", "grant_access": "subscription", "option": "core"}
