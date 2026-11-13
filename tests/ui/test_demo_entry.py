"""A reviewer can open the launcher's root URL in a fresh browser context."""
import re

import pytest
from playwright.sync_api import expect


@pytest.mark.smoke
def test_root_opens_demo_and_home_navigation_keeps_the_session(page, base_url):
    page.goto(f"{base_url}/")
    expect(page).to_have_url(f"{base_url}/seminars/sem-1")
    expect(page.get_by_role("heading", name="Visual Reports Workshop", exact=True)).to_be_visible()

    page.get_by_role("link", name=re.compile(r"^Learnova")).click()
    expect(page).to_have_url(f"{base_url}/catalog/in-person")
    expect(page.get_by_role("heading", name="In-person learning", exact=True)).to_be_visible()
