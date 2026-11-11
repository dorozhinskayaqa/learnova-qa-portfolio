"""Synthetic QA lab scenarios with independent expected outcomes."""
import re
from datetime import datetime, timedelta

import pytest
from playwright.sync_api import Page, expect

from tests.pages.catalog import CatalogPage
from tests.pages.checkout import CheckoutPage
from tests.pages.online_pdp import OnlinePdp
from tests.support.cases import online_case

pytestmark = pytest.mark.online

COURSE = "Data Workbench Series"
LESSON = "Lesson 1: Joins and aggregations"


def seed(page, scenario, case, *, playback=None, mutate=None):
    sc, product_id = online_case(case)
    if playback:
        sc.user["playback"] = playback
    if mutate:
        mutate(sc)
    return scenario(sc, page), product_id


def expect_playing(pdp: OnlinePdp, lesson_id: str, position: str):
    expect(pdp.player).to_have_attribute("data-state", "playing")
    expect(pdp.player).to_have_attribute("data-lesson-id", lesson_id)
    expect(pdp.player).to_contain_text(f"from {position}")


# ------------------------------------------------------------------ product card
@pytest.mark.smoke
def test_card_title_opens_pdp(page: Page, scenario):
    seed(page, scenario, 'web_upgrade')
    CatalogPage(page).open_online().card(COURSE).get_by_role("link", name=COURSE).click()
    expect(page).to_have_url(re.compile(r"/online/course-1$"))


@pytest.mark.parametrize("control", ["Play", "Watch"])
def test_owned_series_card_control_opens_course_with_first_lesson_playing_from_saved_position(page: Page, scenario, control):
    seed(page, scenario, 'owned_series_member', playback={"lesson-1": 125})

    CatalogPage(page).open_online().card(COURSE).get_by_role("link", name=control, exact=True).click()

    pdp = OnlinePdp(page)
    expect(page).to_have_url(re.compile(r"/online/course-1\?lesson=lesson-1&autoplay=1$"))
    expect(pdp.lessons.first).to_have_attribute("aria-current", "true")
    expect_playing(pdp, "lesson-1", "02:05")


def test_owned_series_watch_in_video_block_plays_first_lesson(page: Page, scenario):
    seed(page, scenario, 'owned_series_upgrade', playback={"lesson-1": 42})
    pdp = OnlinePdp(page).open("course-1")
    expect(pdp.player).to_have_attribute("data-state", "idle")

    pdp.video_control("Watch").click()

    expect_playing(pdp, "lesson-1", "00:42")
    expect(pdp.lessons).to_have_count(2)  # sidebar stays the same


@pytest.mark.parametrize("control", ["Play", "Watch"])
def test_owned_session_lesson_card_plays_from_saved_position(page: Page, scenario, control):
    seed(page, scenario, 'owned_session_record_member', playback={"lesson-1": 61})

    CatalogPage(page).open_online().card(LESSON).get_by_role("link", name=control, exact=True).click()

    expect(page).to_have_url(re.compile(r"/online/lesson-1\?autoplay=1$"))
    expect_playing(OnlinePdp(page), "lesson-1", "01:01")


def test_app_upgrade_card_opens_resource_at_offer(page: Page, scenario):
    seed(page, scenario, 'app_upgrade')

    CatalogPage(page).open_online().card(COURSE).get_by_role("link", name="Watch").click()

    pdp = OnlinePdp(page)
    expect(page).to_have_url(re.compile(r"/online/course-1#price-block$"))
    expect(pdp.lead_form).to_be_in_viewport()


@pytest.mark.parametrize("case", ['credit_empty', 'web_upgrade'])
def test_web_catalog_button_opens_resource_without_anchor(page: Page, scenario, case):
    seed(page, scenario, case)
    CatalogPage(page).open_online().card(COURSE).get_by_role("link", name="Watch").click()
    expect(page).to_have_url(re.compile(r"/online/course-1$"))


# ------------------------------------------------------------------ video-block controls
def test_1c_watch_with_membership_opens_tariffs_popup(page: Page, scenario):
    seed(page, scenario, 'owned_series_upgrade')
    pdp = OnlinePdp(page).open("course-1")

    pdp.video_control("Explore Pass options").click()

    popup = pdp.dialog("Choose a Pass")
    expect(popup.get_by_test_id("tariff-option")).to_contain_text("Studio")
    popup.get_by_role("button", name="Choose Studio").click()
    expect(CheckoutPage(page).item).to_have_text("Studio Pass")


def test_2a_future_lesson_shows_start_date_and_countdown(page: Page, scenario):
    sc, _ = online_case('owned_session_scheduled')
    starts_at = datetime.fromisoformat(sc.online[1]["starts_at"].replace("Z", "+00:00"))
    page.clock.set_fixed_time(starts_at - timedelta(days=1, hours=2, minutes=3, seconds=4))
    scenario(sc, page)
    pdp = OnlinePdp(page).open("lesson-1")

    expect(pdp.video_text).to_have_text(f"Start {starts_at.day} {starts_at:%b %Y} at {starts_at:%H:%M}")
    expect(pdp.countdown).to_have_text("1d 02:03:04 left until the start of the webinar.")


def test_archived_content_go_to_catalog_keeps_category(page: Page, scenario):
    seed(page, scenario, 'archived_content')
    pdp = OnlinePdp(page).open("course-1")

    pdp.video_control("Go to catalog").click()

    expect(page).to_have_url(re.compile(r"/catalog/online\?category=analytics$"))
    expect(CatalogPage(page).active_filter).to_have_text("Category: analytics")


def test_preview_opens_trailers_popup(page: Page, scenario):
    seed(page, scenario, 'archived_content')
    pdp = OnlinePdp(page).open("course-1")

    pdp.video_control("Preview").click()

    expect(pdp.dialog("Preview")).to_contain_text("Trailer: course overview")


@pytest.mark.parametrize("case, control", [('trial_ended_web', "Choose a Pass"), ('trial_offer_web', "Explore Pass options")])
def test_site_membership_controls_lead_to_checkout(page: Page, scenario, case, control):
    session, _ = seed(page, scenario, case)
    pdp = OnlinePdp(page).open("course-1")

    pdp.video_control(control).click()
    checkout = CheckoutPage(page)
    expect(checkout.item).to_have_text("Studio Pass")
    checkout.pay()

    expect(page).to_have_url(re.compile(r"/online/course-1\?paid=tariff$"))
    expect(pdp.dialog("Studio Pass ready")).to_be_visible()
    assert session.state()["user"]["subscription"]["status"] == "active"


@pytest.mark.parametrize("case, control", [('trial_ended_app', "Choose a Pass"), ('trial_offer_app', "Explore Pass options")])
def test_app_membership_controls_anchor_to_lead_form(page: Page, scenario, case, control):
    session, _ = seed(page, scenario, case)
    pdp = OnlinePdp(page).open("course-1")

    pdp.video_control(control).click()

    expect(page).to_have_url(re.compile(r"#price-block$"))
    expect(pdp.lead_form).to_be_in_viewport()

    pdp.lead_form.get_by_label("Name").fill("Alex Tester")
    pdp.lead_form.get_by_label("E-mail").fill("alex@example.test")
    pdp.lead_form.get_by_role("button", name="Send").click()
    expect(pdp.lead_form.get_by_text("Thank you!")).to_be_visible()
    assert session.state()["outbox"]["leads"][0]["form"] == "membership_lead"


@pytest.mark.parametrize("case", ['credit_empty', 'app_upgrade', 'web_upgrade'])
def test_watch_anchors_to_price_block(page: Page, scenario, case):
    seed(page, scenario, case)
    pdp = OnlinePdp(page).open("course-1")

    pdp.video_control("Watch").click()

    expect(page).to_have_url(re.compile(r"#price-block$"))
    expect(pdp.price_block).to_be_in_viewport()


@pytest.mark.parametrize(
    "case, control, grant",
    [
        pytest.param('included_free_series', "Watch", "subscription", id="6-free-course-member"),
        pytest.param('trial_offer_web', "Try for 48 hours", "free", id="8-free-course-site"),
        pytest.param('trial_offer_app', "Try for 48 hours", "free", id="9-free-course-app"),
        pytest.param('unlimited_series', "Watch", "subscription", id="10-unlimited-member"),
    ],
)
def test_watch_grants_access_and_plays_first_lesson(page: Page, scenario, case, control, grant):
    session, _ = seed(page, scenario, case)
    pdp = OnlinePdp(page).open("course-1")

    pdp.video_control(control).click()

    expect_playing(pdp, "lesson-1", "00:00")
    expect(pdp.lessons.first).to_have_attribute("aria-current", "true")
    state = session.state()
    assert state["grants"] == [{"item": "course-1", "grant_access": grant}]
    assert "course-1" in state["user"]["access"]


def test_unlimited_series_unlimited_balance_is_not_charged(page: Page, scenario):
    session, _ = seed(page, scenario, 'unlimited_series')
    OnlinePdp(page).open("course-1").video_control("Watch").click()
    expect(OnlinePdp(page).player).to_have_attribute("data-state", "playing")
    assert session.state()["user"]["subscription"]["balance"] == "unlimited"


def test_included_free_session_lesson_direct_link_grants_lesson_access_and_plays(page: Page, scenario):
    session, _ = seed(page, scenario, 'included_free_session')

    pdp = OnlinePdp(page).open("lesson-1")

    expect_playing(pdp, "lesson-1", "00:00")
    state = session.state()
    assert state["grants"] == [{"item": "lesson-1", "grant_access": "subscription"}]
    assert state["user"]["access"] == ["lesson-1"]


def test_included_session_keeps_selected_session_in_parent_context(page: Page, scenario):
    session, _ = seed(page, scenario, 'included_free_session')
    pdp = OnlinePdp(page).open("course-1")

    pdp.lessons.get_by_text("Lesson 2").click()

    expect(page).to_have_url(re.compile(r"/online/course-1\?lesson=lesson-2&autoplay=1$"))
    expect_playing(pdp, "lesson-2", "00:00")
    assert session.state()["user"]["access"] == ["lesson-2"]


@pytest.mark.smoke
def test_credit_offer_watch_asks_to_confirm_and_charges_lesson_credits(page: Page, scenario):
    session, _ = seed(page, scenario, 'credit_offer')
    pdp = OnlinePdp(page).open("course-1")

    pdp.video_control("Watch").click()
    popup = pdp.dialog("Use session credits")
    expect(popup.get_by_test_id("confirm-access-text")).to_have_text(
        "2 lesson credits will be charged from your balance (5 left).")
    popup.get_by_role("button", name="Confirm").click()

    expect_playing(pdp, "lesson-1", "00:00")
    assert session.state()["user"]["subscription"]["balance"] == 3


def test_credit_offer_closing_confirmation_charges_nothing(page: Page, scenario):
    session, _ = seed(page, scenario, 'credit_offer')
    pdp = OnlinePdp(page).open("course-1")

    pdp.video_control("Watch").click()
    pdp.dialog("Use session credits").get_by_role("button", name="Close").click()

    expect(pdp.dialog("Use session credits")).to_be_hidden()
    assert session.state()["user"]["subscription"]["balance"] == 5
    assert session.state()["grants"] == []
