"""Synthetic QA lab scenarios with independent expected outcomes."""
import re

import pytest
from playwright.sync_api import Page, expect

from tests.pages.catalog import CatalogPage
from tests.support.cases import SEMINAR_CASES, seminar_case

pytestmark = pytest.mark.seminar

TITLE = "Visual Reports Workshop"


@pytest.mark.parametrize("case", SEMINAR_CASES)
def test_card_control_is_attend_with_type_depending_on_case(page: Page, scenario, case):
    scenario(seminar_case(case), page)
    card = CatalogPage(page).open_in_person().card(TITLE)

    attend = card.get_by_role("link", name="Details")
    expect(attend).to_be_visible()
    expect(attend).to_have_attribute("data-variant", "primary" if case == 'member_eligible' else "info")


@pytest.mark.smoke
@pytest.mark.parametrize("target", ["Details", TITLE])
def test_card_click_opens_pdp(page: Page, scenario, target):
    scenario(seminar_case('dual_offer'), page)
    card = CatalogPage(page).open_in_person().card(TITLE)

    card.get_by_role("link", name=target).click()

    expect(page).to_have_url(re.compile(r"/seminars/sem-1$"))
    expect(page.get_by_role("heading", level=1)).to_have_text(TITLE)
