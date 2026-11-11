from __future__ import annotations

from playwright.sync_api import Locator

from .base import BasePage


class OnlinePdp(BasePage):
    def open(self, product_id: str, query: str = "") -> "OnlinePdp":
        self.page.goto(f"/online/{product_id}{query}")
        return self

    @property
    def video_block(self) -> Locator:
        return self.page.get_by_test_id("video-block")

    @property
    def video_text(self) -> Locator:
        return self.video_block.get_by_test_id("video-text")

    @property
    def video_controls(self) -> Locator:
        return self.video_block.get_by_test_id("video-controls").get_by_role("button")

    def video_control(self, name: str) -> Locator:
        return self.video_block.get_by_role("button", name=name, exact=True)

    @property
    def countdown(self) -> Locator:
        return self.video_block.get_by_test_id("countdown")

    @property
    def player(self) -> Locator:
        return self.page.get_by_test_id("player")

    @property
    def price_block(self) -> Locator:
        return self.page.locator("#price-block")

    @property
    def lead_form(self) -> Locator:
        return self.page.get_by_test_id("membership-lead-form")

    @property
    def lessons(self) -> Locator:
        return self.page.get_by_role("navigation", name="Lessons").get_by_role("link")
