from __future__ import annotations

from decimal import Decimal

from playwright.sync_api import Page

from framework.pages.base_page import BasePage
from framework.utils.helpers import parse_money


class OrderConfirmationPage(BasePage):
    path = "/orders/"
    root_test_id = "order-complete-page"

    def __init__(self, page: Page, base_url: str) -> None:
        super().__init__(page, base_url)
        self.heading = page.get_by_test_id("order-confirmation-heading")
        self.order_number_label = page.get_by_test_id("order-number")
        self.email_label = page.get_by_test_id("order-email")
        self.total_label = page.get_by_test_id("order-total")
        self.payment_label = page.get_by_test_id("order-payment")

    def heading_text(self) -> str:
        return self.text_of(self.heading)

    def order_number(self) -> str:
        return self.text_of(self.order_number_label)

    def email(self) -> str:
        return self.text_of(self.email_label)

    def total(self) -> Decimal:
        return parse_money(self.text_of(self.total_label))

    def payment_method(self) -> str:
        return self.text_of(self.payment_label)
