from __future__ import annotations

from playwright.sync_api import Locator

from .base import BasePage


class SeminarPdp(BasePage):
    def open(self, seminar_id: str = "sem-1") -> "SeminarPdp":
        self.page.goto(f"/seminars/{seminar_id}")
        return self

    # --- price block ------------------------------------------------------
    @property
    def price_block(self) -> Locator:
        return self.page.get_by_test_id("price-block")

    def _in_block(self, test_id: str) -> Locator:
        return self.price_block.get_by_test_id(test_id)

    @property
    def status(self) -> Locator:
        return self._in_block("status")

    @property
    def text(self) -> Locator:
        return self._in_block("block-text")

    @property
    def tickets(self) -> Locator:
        return self._in_block("tickets")

    @property
    def old_price(self) -> Locator:
        return self._in_block("old-price")

    def control(self, name: str) -> Locator:
        return self.price_block.get_by_role("button", name=name, exact=True)

    @property
    def to_wishlist(self) -> Locator:
        return self.price_block.get_by_role("button", name="To wishlist")

    @property
    def in_wishlist(self) -> Locator:
        return self.price_block.get_by_role("link", name="In wishlist")

    # --- tabs -------------------------------------------------------------
    @property
    def tabs(self) -> Locator:
        return self.price_block.get_by_role("tab")

    def tab(self, name: str) -> Locator:
        return self.price_block.get_by_role("tab", name=name)

    def panel(self, kind: str) -> Locator:
        """Visible panel: 'subscription' or 'ticket' (works with and without tabs)."""
        return self.price_block.locator(f"#panel-{kind}, [data-testid=panel-{kind}]")

    def ticket_quantity(self) -> Locator:
        return self.price_block.get_by_label("Number of tickets")

    # --- pop-ups ----------------------------------------------------------
    @property
    def options_popup(self) -> Locator:
        return self.dialog("Choose a ticket type")

    def choose_option(self, name: str) -> None:
        self.options_popup.get_by_label(name).check()
