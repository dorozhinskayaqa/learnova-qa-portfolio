"""Synthetic QA lab scenarios with independent expected outcomes."""
import pytest
from playwright.sync_api import Page, expect

from tests.pages.seminar_pdp import SeminarPdp
from tests.support.builders import subscription
from tests.support.cases import seminar_case

pytestmark = pytest.mark.seminar

CONFIRMATION = "Your seat is held. Workshop notes will be available in your account."


@pytest.mark.smoke
def test_register_shows_confirmation_then_attendee_popup(page: Page, scenario):
    scenario(seminar_case('member_eligible'), page)
    pdp = SeminarPdp(page).open()

    pdp.control("Reserve seat").click()

    confirmation = pdp.dialog("Seat reserved")
    expect(confirmation).to_contain_text(CONFIRMATION)
    expect(pdp.dialog("Attendee details")).to_be_hidden()

    confirmation.get_by_role("button", name="Close").click()

    expect(confirmation).to_be_hidden()
    expect(pdp.dialog("Attendee details")).to_be_visible()


def test_confirmation_closed_by_system_also_opens_attendee_popup(page: Page, scenario):
    page.clock.install()
    scenario(seminar_case('member_eligible'), page)
    pdp = SeminarPdp(page).open()

    pdp.control("Reserve seat").click()
    expect(pdp.dialog("Seat reserved")).to_be_visible()

    page.clock.run_for(12_000)  # auto-close timeout of the confirmation pop-up

    expect(pdp.dialog("Seat reserved")).to_be_hidden()
    expect(pdp.dialog("Attendee details")).to_be_visible()


def test_register_side_effects(page: Page, scenario):
    """Access granted, 1 seminar written off, CRM lead + e-mail sent, seminar removed from wishlist."""
    session = scenario(seminar_case('member_eligible', user_overrides={"wishlist": ["sem-1"]}), page)
    pdp = SeminarPdp(page).open()

    pdp.control("Reserve seat").click()
    expect(pdp.dialog("Seat reserved")).to_be_visible()

    state = session.state()
    assert state["user"]["seminar_tickets"] == {"sem-1": 1}
    assert state["user"]["subscription"]["balance"] == 4
    assert state["grants"] == [{"item": "sem-1", "grant_access": "subscription", "option": None}]
    assert state["outbox"]["crm"] == [{"type": "workshop_reservation", "item": "sem-1", "option": None}]
    assert [m["to"] for m in state["outbox"]["email"]] == ["events@learnova.example"]
    assert state["user"]["wishlist"] == []


def test_unlimited_balance_is_not_written_off(page: Page, scenario):
    session = scenario(seminar_case('member_eligible', user_overrides={"subscription": subscription(balance="unlimited")}), page)
    pdp = SeminarPdp(page).open()

    pdp.control("Reserve seat").click()
    expect(pdp.dialog("Seat reserved")).to_be_visible()

    assert session.state()["user"]["subscription"]["balance"] == "unlimited"


def test_after_registration_pdp_shows_seminar_in_access(page: Page, scenario):
    scenario(seminar_case('member_eligible'), page)
    pdp = SeminarPdp(page).open()
    pdp.control("Reserve seat").click()
    expect(pdp.dialog("Seat reserved")).to_be_visible()

    page.reload()

    expect(pdp.tickets).to_have_text("You have 1 ticket")
    expect(pdp.control("Reserve seat")).to_have_count(0)
