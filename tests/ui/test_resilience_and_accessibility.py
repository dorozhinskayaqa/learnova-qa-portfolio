"""Synthetic QA lab scenarios with independent expected outcomes."""
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qs, urlparse

import pytest
from playwright.sync_api import Page, expect

from tests.pages.checkout import CheckoutPage
from tests.pages.online_pdp import OnlinePdp
from tests.pages.seminar_pdp import SeminarPdp
from tests.support.builders import option, subscription
from tests.support.cases import online_case, seminar_case


@pytest.mark.resilience
def test_registration_failure_keeps_state_and_allows_safe_retry(page: Page, scenario):
    session = scenario(seminar_case('member_eligible'), page)
    before = session.state()
    pdp = SeminarPdp(page).open()
    page.route("**/api/seminars/*/register", lambda route: route.fulfill(status=503, json={"error": "unavailable"}))
    pdp.control("Reserve seat").click()
    expect(page.get_by_role("alert")).to_contain_text("Please try again")
    expect(pdp.dialog("Seat reserved")).to_be_hidden()
    expect(pdp.control("Reserve seat")).to_be_enabled()
    assert session.state() == before
    page.unroute("**/api/seminars/*/register")
    pdp.control("Reserve seat").click()
    expect(pdp.dialog("Seat reserved")).to_be_visible()
    state = session.state()
    assert state["user"]["subscription"]["balance"] == 4
    assert len(state["grants"]) == len(state["outbox"]["email"]) == 1


@pytest.mark.resilience
def test_lost_checkout_response_retry_does_not_duplicate_order(page: Page, scenario):
    session = scenario(seminar_case('ticket_only'), page)
    SeminarPdp(page).open().control("Buy now").click()

    def commit_then_drop(route):
        response = route.fetch()
        assert response.status == 201
        route.abort("failed")

    page.route("**/api/checkout", commit_then_drop, times=1)
    CheckoutPage(page).pay()
    expect(page.get_by_role("alert")).to_be_visible()
    assert len(session.state()["orders"]) == 1
    CheckoutPage(page).pay()
    expect(page.get_by_test_id("order-success")).to_be_visible()
    assert len(session.state()["orders"]) == 1
    assert session.state()["user"]["seminar_tickets"] == {"sem-1": 1}


@pytest.mark.accessibility
@pytest.mark.cross_browser
def test_modal_focus_is_contained_and_escape_restores_trigger(page: Page, scenario):
    scenario(seminar_case('ticket_only', seminar_overrides={"options": [option("core"), option("plus")]}), page)
    pdp = SeminarPdp(page).open()
    trigger = pdp.control("Buy now")
    trigger.focus()
    page.keyboard.press("Enter")
    popup = pdp.options_popup
    close = popup.get_by_role("button", name="Close")
    confirm = popup.get_by_role("button", name="Buy now")
    expect(close).to_be_focused()
    page.keyboard.press("Shift+Tab")
    expect(confirm).to_be_focused()
    page.keyboard.press("Tab")
    expect(close).to_be_focused()
    page.keyboard.press("Escape")
    expect(popup).to_be_hidden()
    expect(trigger).to_be_focused()


@pytest.mark.accessibility
@pytest.mark.cross_browser
def test_tabs_support_arrow_keys_and_panel_visibility(page: Page, scenario):
    scenario(seminar_case('dual_offer'), page)
    pdp = SeminarPdp(page).open()
    pdp.tab("Studio Pass").focus()
    page.keyboard.press("ArrowRight")
    expect(pdp.tab("Single workshop")).to_be_focused()
    expect(pdp.panel("ticket")).to_be_visible()
    expect(pdp.panel("subscription")).to_be_hidden()
    page.keyboard.press("Home")
    expect(pdp.tab("Studio Pass")).to_be_focused()
    expect(pdp.panel("subscription")).to_be_visible()


@pytest.mark.pinned
@pytest.mark.resilience
def test_pinned_checkout_preserves_quantity_and_option(mobile: Page, scenario):
    scenario(seminar_case('dual_offer', seminar_overrides={"options": [option("core"), option("plus", "Plus", price_eur=800)]}), mobile)
    pdp = SeminarPdp(mobile).open()
    pdp.tab("Single workshop").click()
    for _ in range(2):
        pdp.price_block.get_by_role("button", name="Increase tickets").click()
    pdp.scroll_into_description()
    pdp.pinned.control.click()
    pdp.choose_option("Plus")
    pdp.options_popup.get_by_role("button", name="Buy now").click()
    expect(CheckoutPage(mobile).total).to_have_text("Total: €2,400")
    query = parse_qs(urlparse(mobile.url).query)
    assert query == {"item": ["seminar:sem-1"], "qty": ['archived_content'], "option": ["plus"]}


@pytest.mark.resilience
def test_promotion_expiry_refreshes_price_with_server_clock(page: Page, scenario):
    start = datetime(2027, 1, 1, tzinfo=timezone.utc)
    sc = seminar_case('ticket_only', user_overrides={"personal_discount": 10}, seminar_overrides={
        "promo": {"percent": 20, "ends_at": (start + timedelta(seconds=10)).isoformat()}})
    sc.now = start.isoformat()
    page.clock.install(time=start)
    session = scenario(sc, page)
    pdp = SeminarPdp(page).open()
    expect(pdp.panel("ticket").get_by_test_id("price")).to_have_text("€400 per ticket")
    response = session.http.post(session.base_url + "/__test__/clock", json={"now": (start + timedelta(seconds=11)).isoformat()}, timeout=10)
    assert response.status_code == 200
    page.clock.run_for(11_000)
    expect(pdp.panel("ticket").get_by_test_id("price")).to_have_text("€450 per ticket")
    pdp.control("Buy now").click()
    expect(CheckoutPage(page).total).to_have_text("Total: €450")


@pytest.mark.parametrize("platform", ["site", "app"])
@pytest.mark.parametrize("case,label", [('archived', "Go to catalog"), ('full', "Join the waiting list"), ('ticket_only', "Buy now"), ('member_eligible', "Reserve seat")])
def test_shared_seminar_states_render_on_both_platforms(page: Page, scenario, platform, case, label):
    scenario(seminar_case(case, platform=platform), page)
    expect(SeminarPdp(page).open().control(label)).to_be_visible()


@pytest.mark.parametrize("mode", [["paid"], ["subscription", "paid"]])
def test_owned_seminar_still_sells_additional_paid_tickets(page: Page, scenario, mode):
    scenario(seminar_case('enrolled_paid', seminar_overrides={"access_modes": mode}), page)
    pdp = SeminarPdp(page).open()
    expect(pdp.tickets).to_have_text("You have 2 tickets")
    pdp.control("Buy now").click()
    expect(CheckoutPage(page).line).to_have_text("1 ticket")


@pytest.mark.parametrize("case", ['owned_series_upcoming', 'owned_series_member', 'owned_series_upgrade', 'owned_series_app'])
def test_owned_course_card_resumes_first_lesson_in_every_subcase(page: Page, scenario, case):
    from tests.pages.catalog import CatalogPage
    sc, _ = online_case(case)
    sc.user["playback"] = {"lesson-1": 125}
    scenario(sc, page)
    CatalogPage(page).open_online().card("Data Workbench Series").get_by_role("link", name="Watch", exact=True).click()
    expect(OnlinePdp(page).player).to_have_attribute("data-state", "playing")
    expect(OnlinePdp(page).player).to_contain_text("02:05")


@pytest.mark.parametrize("status", ["active", "renewal_window"])
def test_online_grace_membership_has_same_credit_flow(page: Page, scenario, status):
    sc, pid = online_case('credit_offer')
    sc.user["subscription"] = subscription(status=status)
    session = scenario(sc, page)
    pdp = OnlinePdp(page).open(pid)
    pdp.video_control("Watch").click()
    pdp.dialog("Use session credits").get_by_role("button", name="Confirm").click()
    expect(pdp.player).to_have_attribute("data-state", "playing")
    assert session.state()["user"]["subscription"]["balance"] == 3


@pytest.mark.pinned
def test_owned_content_does_not_show_purchase_countdown(mobile: Page, scenario):
    from tests.support.builders import promo
    sc, pid = online_case('owned_series_member')
    sc.tariff["promo"] = promo(20)
    scenario(sc, mobile)
    pdp = OnlinePdp(mobile).open(pid)
    pdp.scroll_into_description()
    expect(pdp.pinned.timer).to_be_hidden()
