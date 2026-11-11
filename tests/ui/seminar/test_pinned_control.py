"""Synthetic QA lab scenarios with independent expected outcomes."""
import re
from datetime import datetime, timedelta

import pytest
from playwright.sync_api import Page, expect

from tests.pages.seminar_pdp import SeminarPdp
from tests.support.builders import option, promo
from tests.support.cases import seminar_case

pytestmark = [pytest.mark.seminar, pytest.mark.pinned]

PINNED_LABEL = {'archived': "Go to catalog", 'full': "Join the waiting list", 'enrolled_paid': "Buy now", 'ticket_only': "Buy now",
                'member_eligible': "Reserve seat", 'plan_offer': "Choose Studio Pass", 'dual_offer': "Choose Studio Pass", 'app_ticket': "Buy now"}
TIMER_LEFT = timedelta(days=1, hours=2, minutes=3, seconds=4)


def open_mobile(mobile: Page, scenario, case: str, **kw) -> SeminarPdp:
    scenario(seminar_case(case, **kw), mobile)
    return SeminarPdp(mobile).open()


def freeze_clock_before(page: Page, ends_at: str, left: timedelta = TIMER_LEFT) -> None:
    page.clock.set_fixed_time(datetime.fromisoformat(ends_at.replace("Z", "+00:00")) - left)


@pytest.mark.parametrize("case", list(PINNED_LABEL))
def test_main_control_is_pinned(mobile: Page, scenario, case):
    pdp = open_mobile(mobile, scenario, case)

    pdp.scroll_into_description()

    expect(pdp.pinned.root).to_be_visible()
    expect(pdp.pinned.control).to_have_text(PINNED_LABEL[case])


@pytest.mark.parametrize("case", ['enrolled_member_only', 'app_plan_notice'])
def test_no_pinned_block_when_price_block_has_no_control(mobile: Page, scenario, case):
    pdp = open_mobile(mobile, scenario, case)
    pdp.scroll_into_description()
    expect(pdp.pinned.root).to_have_count(0)


def test_pinned_block_hides_while_original_control_is_on_screen(mobile: Page, scenario):
    pdp = open_mobile(mobile, scenario, 'ticket_only')

    pdp.control("Buy now").scroll_into_view_if_needed()
    expect(pdp.pinned.root).to_be_hidden()

    pdp.scroll_into_description()
    expect(pdp.pinned.root).to_be_visible()


def test_not_pinned_on_desktop(page: Page, scenario):
    scenario(seminar_case('ticket_only'), page)
    pdp = SeminarPdp(page).open()

    pdp.scroll_into_description()

    expect(pdp.pinned.root).to_be_hidden()


def test_dual_offer_pinned_control_follows_active_tab(mobile: Page, scenario):
    pdp = open_mobile(mobile, scenario, 'dual_offer')
    expect(pdp.pinned.control).to_have_text("Choose Studio Pass")

    pdp.tab("Single workshop").click()
    pdp.scroll_into_description()

    expect(pdp.pinned.control).to_have_text("Buy now")


# ------------------------------------------------------------------ same behaviour as original
def test_pinned_control_works_like_original_waiting_list(mobile: Page, scenario):
    pdp = open_mobile(mobile, scenario, 'full')
    pdp.pinned.control.click()
    expect(pdp.dialog("Join the waiting list")).to_be_visible()


def test_pinned_control_works_like_original_buy_now(mobile: Page, scenario):
    pdp = open_mobile(mobile, scenario, 'ticket_only')
    pdp.pinned.control.click()
    expect(mobile).to_have_url(re.compile(r"/checkout\?item=seminar:sem-1&qty=1$"))


def test_pinned_control_of_event_with_options_opens_option_popup(mobile: Page, scenario):
    pdp = open_mobile(mobile, scenario, 'dual_offer',
                      seminar_overrides={"options": [option("core"), option("plus", "Plus")]})
    pdp.pinned.control.click()
    expect(pdp.options_popup).to_be_visible()


# ------------------------------------------------------------------ heart icon
@pytest.mark.parametrize("case", ['full', 'enrolled_paid', 'ticket_only', 'member_eligible', 'plan_offer', 'dual_offer', 'app_ticket'])
def test_heart_icon_is_shown(mobile: Page, scenario, case):
    pdp = open_mobile(mobile, scenario, case)
    expect(pdp.pinned.heart).to_be_visible()


def test_archived_workshop_has_no_saved_item_icon(mobile: Page, scenario):
    pdp = open_mobile(mobile, scenario, 'archived')
    expect(pdp.pinned.root).to_be_visible()
    expect(pdp.pinned.heart).to_have_count(0)


def test_heart_icon_adds_to_wishlist(mobile: Page, scenario):
    session = scenario(seminar_case('ticket_only'), mobile)
    pdp = SeminarPdp(mobile).open()

    pdp.pinned.heart.click()

    expect(pdp.pinned.heart).to_have_attribute("aria-pressed", "true")
    expect(pdp.in_wishlist).to_be_attached()
    assert session.state()["user"]["wishlist"] == ["sem-1"]


# ------------------------------------------------------------------ timer
def test_timer_is_shown_when_product_promotion_beats_personal_discount(mobile: Page, scenario):
    sc = seminar_case('ticket_only', seminar_overrides={"promo": promo(20)}, user_overrides={"personal_discount": 10})
    freeze_clock_before(mobile, sc.seminars[0]["promo"]["ends_at"])
    scenario(sc, mobile)
    pdp = SeminarPdp(mobile).open()

    expect(pdp.pinned.timer).to_be_visible()
    expect(pdp.pinned.timer).to_contain_text("Hurry up! -20%")
    expect(pdp.pinned.timer).to_contain_text("1d 02:03:04 left")


def test_timer_counts_down(mobile: Page, scenario):
    sc = seminar_case('ticket_only', seminar_overrides={"promo": promo(20)})
    ends_at = sc.seminars[0]["promo"]["ends_at"]
    start = datetime.fromisoformat(ends_at.replace("Z", "+00:00")) - timedelta(seconds=90)
    mobile.clock.install(time=start - timedelta(seconds=5))
    scenario(sc, mobile)
    pdp = SeminarPdp(mobile).open()
    mobile.clock.pause_at(start)
    expect(pdp.pinned.timer).to_contain_text("00:01:30 left")

    mobile.clock.run_for(31_000)

    expect(pdp.pinned.timer).to_contain_text("00:00:59 left")


@pytest.mark.parametrize("personal", [pytest.param(20, id="equal"), pytest.param(30, id="personal-higher")])
def test_timer_hidden_when_personal_discount_is_not_lower(mobile: Page, scenario, personal):
    pdp = open_mobile(mobile, scenario, 'ticket_only', seminar_overrides={"promo": promo(20)},
                      user_overrides={"personal_discount": personal})
    expect(pdp.pinned.root).to_be_visible()
    expect(pdp.pinned.timer).to_be_hidden()


@pytest.mark.parametrize("case", ['archived', 'full', 'member_eligible'])
def test_non_purchase_workshop_controls_have_no_urgency(mobile: Page, scenario, case):
    pdp = open_mobile(mobile, scenario, case, seminar_overrides={"promo": promo(20)},
                      tariff_overrides={"promo": promo(20)})
    expect(pdp.pinned.root).to_be_visible()
    expect(pdp.pinned.timer).to_be_hidden()


def test_dual_offer_timer_taken_from_active_tab(mobile: Page, scenario):
    """Tariff is on sale, the seminar is not: timer on the subscription tab only."""
    pdp = open_mobile(mobile, scenario, 'dual_offer', tariff_overrides={"promo": promo(15)})
    expect(pdp.pinned.timer).to_contain_text("Hurry up! -15%")

    pdp.tab("Single workshop").click()
    pdp.scroll_into_description()

    expect(pdp.pinned.timer).to_be_hidden()
