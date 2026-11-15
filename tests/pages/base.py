from __future__ import annotations

from playwright.sync_api import Locator, Page


class BasePage:
    path = "/"

    def __init__(self, page: Page):
        self.page = page

    def dialog(self, name: str) -> Locator:
        return self.page.get_by_role("dialog", name=name)

    def scroll_into_description(self) -> None:
        """Place Program below the floating navigation using document coordinates.

        Both the video block (above) and the price block (below) are then off-screen,
        which is the moment the pinned control must appear on mobile.
        """
        self.page.get_by_role("heading", name="Program", exact=True).evaluate("""el => {
            const header = document.querySelector('header');
            const clearance = (header?.offsetHeight || 0) + 40;
            window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - clearance);
        }""")

    @property
    def pinned(self) -> "PinnedBar":
        return PinnedBar(self.page)


class PinnedBar:
    """Sticky bar with the main control, shown on mobile while the original control is off-screen."""

    def __init__(self, page: Page):
        self.root = page.get_by_test_id("pinned-bar")
        self.control = self.root.locator("[data-pinned-proxy]")
        self.heart = self.root.get_by_role("button", name="wishlist")
        self.timer = self.root.get_by_test_id("pinned-timer")
