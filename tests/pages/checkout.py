from __future__ import annotations

from .base import BasePage


class CheckoutPage(BasePage):
    @property
    def item(self):
        return self.page.get_by_test_id("checkout-item")

    @property
    def line(self):
        return self.page.get_by_test_id("checkout-line")

    @property
    def total(self):
        return self.page.get_by_test_id("checkout-total")

    def pay(self) -> None:
        self.page.get_by_role("button", name="Pay").click()
