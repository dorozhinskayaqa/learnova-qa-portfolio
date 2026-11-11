"""Synthetic QA lab scenarios with independent expected outcomes."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

import pytest
from playwright.sync_api import Page, expect

from tests.pages.catalog import CatalogPage
from tests.pages.online_pdp import OnlinePdp
from tests.support.cases import ONLINE_CASES, online_case

pytestmark = pytest.mark.online

PREVIEW = ("Preview", "plain")


@dataclass
class Row:
    card: str | None                       # variant of the card 'Watch' control, None = no control
    text: str | re.Pattern | None          # video-block text
    controls: list = field(default_factory=list)  # [(label, variant)]
    price: bool = False                    # price block (site) / lead form in its place (App mode)


EXPECTED: dict[str, Row] = {
    'owned_series_upcoming': Row("primary", "In access", [("Watch", "primary")]),
    'owned_series_member': Row("primary", "In access", [("Watch", "primary")]),
    'owned_series_upgrade': Row("primary", "Keep learning with a Studio Pass.",
              [("Watch", "primary"), ("Explore Pass options", "danger")], price=True),
    'owned_series_app': Row("primary", "In access", [("Watch", "primary")], price=True),
    'owned_session_scheduled': Row("primary", re.compile(r"^Start \d{1,2} [A-Z][a-z]{2} \d{4} at \d{2}:\d{2}$")),
    'owned_session_live': Row("primary", None),
    'owned_session_preparing': Row("primary", "The live room is being prepared."),
    'owned_session_record_member': Row("primary", None),
    'owned_session_record_guest': Row("primary", None, price=True),
    'owned_session_record_app': Row("primary", None, price=True),
    'owned_session_no_recording': Row("primary", "A recording is not available for this session."),
    'archived_content': Row(None, "This item has been retired. Browse related resources.", [("Go to catalog", "danger"), PREVIEW]),
    'trial_ended_web': Row("primary", "Your preview period has ended. Choose a Pass to continue.",
             [("Choose a Pass", "danger"), PREVIEW], price=True),
    'trial_ended_app': Row("primary", "Your preview period has ended. Choose a Pass to continue.",
             [("Choose a Pass", "danger"), PREVIEW], price=True),
    'included_free_series': Row("primary", "Included in your Pass. Open the first session when ready.", [("Watch", "primary"), PREVIEW]),
    'included_free_session': Row("primary", None),
    'trial_offer_web': Row("primary", "Try the series for 48 hours or choose a Studio Pass.",
             [("Try for 48 hours", "primary"), ("Explore Pass options", "danger")], price=True),
    'trial_offer_app': Row("primary", "Start a 48-hour preview or explore Pass options.",
             [("Try for 48 hours", "primary"), ("Explore Pass options", "danger")], price=True),
    'unlimited_series': Row("primary", "Your Pass includes this series.", [("Watch", "primary"), PREVIEW]),
    'unlimited_session': Row("primary", "In access", [("Watch", "primary")]),  # = demo state
    'credit_offer': Row("primary", "Open this series using 2 session credits.", [("Watch", "primary"), PREVIEW]),
    'credit_empty': Row("info", "Your credit balance is empty. Review Pass options.", [("Watch", "danger"), PREVIEW], price=True),
    'app_upgrade': Row("info", "A Studio Pass unlocks this resource.", [("Watch", "danger"), PREVIEW], price=True),
    'web_upgrade': Row("info", "Explore this resource and 120+ workshop hours with a Pass.",
              [("Watch", "danger"), PREVIEW], price=True),
}

TITLES = {"course-1": "Data Workbench Series", "lesson-1": "Lesson 1: Joins and aggregations"}


def test_expected_table_covers_every_spec_case():
    assert list(EXPECTED) == ONLINE_CASES


@pytest.mark.parametrize("case", ONLINE_CASES)
def test_product_card_control(page: Page, scenario, case):
    sc, product_id = online_case(case)
    scenario(sc, page)
    card = CatalogPage(page).open_online().card(TITLES[product_id])
    expected = EXPECTED[case].card

    watch = card.get_by_role("link", name="Watch", exact=True)
    if expected is None:
        expect(card).to_be_visible()
        expect(watch).to_have_count(0)
        expect(card.get_by_role("link", name="Play")).to_have_count(0)
    else:
        expect(watch).to_have_attribute("data-variant", expected)
        expect(card.get_by_role("link", name="Play")).to_be_visible()


@pytest.mark.parametrize("case", ONLINE_CASES)
def test_video_block_and_price_block(page: Page, scenario, case):
    sc, product_id = online_case(case)
    scenario(sc, page)
    pdp = OnlinePdp(page).open(product_id)
    row = EXPECTED[case]

    if row.text is None:
        expect(pdp.video_text).to_have_count(0)
    else:
        expect(pdp.video_text).to_have_text(row.text)

    expect(pdp.video_controls).to_have_text([label for label, _ in row.controls])
    for label, variant in row.controls:
        expect(pdp.video_control(label)).to_have_attribute("data-variant", variant)

    if not row.price:
        expect(pdp.price_block).to_have_count(0)
    elif sc.platform == "site":
        expect(page.get_by_test_id("price-block")).to_be_visible()
    else:  # App mode: the Pass cannot be bought in the app, a lead form takes its place
        expect(pdp.lead_form).to_be_visible()
        expect(page.get_by_test_id("price-block")).to_have_count(0)


@pytest.mark.parametrize("case", ['archived_content', 'trial_ended_web', 'included_free_series', 'unlimited_series', 'credit_offer', 'credit_empty', 'web_upgrade'])
def test_preview_control_is_hidden_without_uploaded_previews(page: Page, scenario, case):
    sc, product_id = online_case(case)
    for p in sc.online:
        p["previews"] = []
    scenario(sc, page)
    pdp = OnlinePdp(page).open(product_id)

    expect(pdp.video_control("Preview")).to_have_count(0)
