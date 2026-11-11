"""Synthetic QA lab scenarios with independent expected outcomes."""
import re

import pytest
from playwright.sync_api import Page, expect

from tests.pages.online_pdp import OnlinePdp
from tests.support.builders import promo
from tests.support.cases import ONLINE_CASES, online_case

pytestmark = [pytest.mark.online, pytest.mark.pinned]

PINNED = {
    'owned_series_upcoming': "Watch", 'owned_series_member': "Watch", 'owned_series_upgrade': "Choose Studio Pass", 'owned_series_app': "Watch",
    'owned_session_scheduled': None, 'owned_session_live': None, 'owned_session_preparing': None, 'owned_session_record_member': None, 'owned_session_record_guest': "Choose Studio Pass", 'owned_session_record_app': None, 'owned_session_no_recording': None,
    'archived_content': "Go to catalog", 'trial_ended_web': "Choose Studio Pass", 'trial_ended_app': "Choose a Pass", 'included_free_series': "Watch", 'included_free_session': None,
    'trial_offer_web': "Choose Studio Pass", 'trial_offer_app': "Try for 48 hours", 'unlimited_series': "Watch", 'unlimited_session': "Watch", 'credit_offer': "Watch",
    'credit_empty': "Choose Studio Pass", 'app_upgrade': "Watch", 'web_upgrade': "Choose Studio Pass",
}
HEART_CASES = {'credit_offer', 'credit_empty', 'app_upgrade', 'web_upgrade'}


def open_mobile(mobile: Page, scenario, case: str, tariff_promo=None):
    sc, product_id = online_case(case)
    if tariff_promo:
        sc.tariff["promo"] = tariff_promo
    session = scenario(sc, mobile)
    pdp = OnlinePdp(mobile).open(product_id)
    pdp.scroll_into_description()
    return pdp, session


def test_pinned_table_covers_every_spec_case():
    assert list(PINNED) == ONLINE_CASES


@pytest.mark.parametrize("case", ONLINE_CASES)
def test_pinned_control_per_case(mobile: Page, scenario, case):
    pdp, _ = open_mobile(mobile, scenario, case)

    if PINNED[case] is None:
        expect(pdp.pinned.root).to_have_count(0)
    else:
        expect(pdp.pinned.root).to_be_visible()
        expect(pdp.pinned.control).to_have_text(PINNED[case])


@pytest.mark.parametrize("case", [c for c, label in PINNED.items() if label])
def test_saved_item_icon_is_limited_to_locked_resource_offers(mobile: Page, scenario, case):
    pdp, _ = open_mobile(mobile, scenario, case)
    expect(pdp.pinned.heart).to_have_count(1 if case in HEART_CASES else 0)


def test_not_pinned_on_desktop(page: Page, scenario):
    sc, product_id = online_case('web_upgrade')
    scenario(sc, page)
    pdp = OnlinePdp(page).open(product_id)
    pdp.scroll_into_description()
    expect(pdp.pinned.root).to_be_hidden()


def test_timer_shown_when_tariff_is_under_promotion(mobile: Page, scenario):
    pdp, _ = open_mobile(mobile, scenario, 'web_upgrade', tariff_promo=promo(25))
    expect(pdp.pinned.timer).to_contain_text("Hurry up! -25%")
    expect(pdp.pinned.timer).to_contain_text(re.compile(r"\d+d \d{2}:\d{2}:\d{2} left"))


def test_no_timer_without_tariff_promotion(mobile: Page, scenario):
    pdp, _ = open_mobile(mobile, scenario, 'web_upgrade')
    expect(pdp.pinned.root).to_be_visible()
    expect(pdp.pinned.timer).to_be_hidden()


def test_pinned_control_works_like_original_confirm_credits(mobile: Page, scenario):
    pdp, _ = open_mobile(mobile, scenario, 'credit_offer')
    pdp.pinned.control.click()
    expect(pdp.dialog("Use session credits")).to_be_visible()


def test_pinned_control_works_like_original_checkout(mobile: Page, scenario):
    pdp, _ = open_mobile(mobile, scenario, 'web_upgrade')
    pdp.pinned.control.click()
    expect(mobile).to_have_url(re.compile(r"/checkout\?item=tariff:pro"))


def test_heart_adds_course_to_wishlist(mobile: Page, scenario):
    pdp, session = open_mobile(mobile, scenario, 'credit_empty')
    pdp.pinned.heart.click()
    expect(pdp.pinned.heart).to_have_attribute("aria-pressed", "true")
    assert session.state()["user"]["wishlist"] == ["course-1"]
