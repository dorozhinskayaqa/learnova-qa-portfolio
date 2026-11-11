from __future__ import annotations

from playwright.sync_api import Locator

from .base import BasePage


class CatalogPage(BasePage):
    def open_in_person(self, category: str | None = None) -> "CatalogPage":
        self.page.goto("/catalog/in-person" + (f"?category={category}" if category else ""))
        return self

    def open_online(self, category: str | None = None) -> "CatalogPage":
        self.page.goto("/catalog/online" + (f"?category={category}" if category else ""))
        return self

    def card(self, title: str) -> Locator:
        return self.page.get_by_test_id("product-card").filter(has=self.page.get_by_role("heading", name=title))

    @property
    def active_filter(self) -> Locator:
        return self.page.get_by_test_id("active-filter")
