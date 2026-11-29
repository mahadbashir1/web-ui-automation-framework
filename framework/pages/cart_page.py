from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from playwright.sync_api import Page

from framework.pages.base_page import BasePage
from framework.utils.helpers import parse_int, parse_money


@dataclass(frozen=True)
class CartLine:
    name: str
    price: Decimal
    quantity: int
    total: Decimal


class CartPage(BasePage):
    path = "/cart"
    root_test_id = "cart-page"

    def __init__(self, page: Page, base_url: str) -> None:
        super().__init__(page, base_url)
        self.rows = page.get_by_test_id("cart-item")
        self.subtotal_label = page.get_by_test_id("cart-subtotal")
        self.discount_label = page.get_by_test_id("cart-discount")
        self.shipping_label = page.get_by_test_id("cart-shipping")
        self.total_label = page.get_by_test_id("cart-total")
        self.checkout_button = page.get_by_test_id("checkout-button")
        self.continue_button = page.get_by_test_id("continue-shopping-button")
        self.empty_message = page.get_by_test_id("empty-cart")

    def lines(self) -> list[CartLine]:
        result = []
        for row in self.rows.all():
            result.append(
                CartLine(
                    name=row.get_by_test_id("cart-item-name").inner_text().strip(),
                    price=parse_money(row.get_by_test_id("cart-item-price").inner_text()),
                    quantity=parse_int(row.get_by_test_id("cart-item-quantity").inner_text()),
                    total=parse_money(row.get_by_test_id("cart-item-total").inner_text()),
                )
            )
        return result

    def item_names(self) -> list[str]:
        return [line.name for line in self.lines()]

    def quantity_of(self, product_name: str) -> int:
        for line in self.lines():
            if line.name == product_name:
                return line.quantity
        raise AssertionError(f"'{product_name}' is not in the cart")

    def remove(self, product_name: str) -> CartPage:
        row = self.rows.filter(has_text=product_name)
        self.click(row.get_by_test_id("remove-item-button"), f"Remove button for '{product_name}'")
        return self.wait_until_loaded()

    def subtotal(self) -> Decimal:
        return parse_money(self.text_of(self.subtotal_label))

    def discount(self) -> Decimal:
        """Discount as a positive amount (the UI renders it as "-$3.50")."""
        if not self.discount_label.count():
            return Decimal("0")
        return abs(parse_money(self.text_of(self.discount_label)))

    def shipping(self) -> Decimal:
        return parse_money(self.text_of(self.shipping_label))

    def shipping_text(self) -> str:
        return self.text_of(self.shipping_label)

    def total(self) -> Decimal:
        return parse_money(self.text_of(self.total_label))

    def is_empty(self) -> bool:
        return self.empty_message.is_visible()

    def proceed_to_checkout(self) -> None:
        self.click(self.checkout_button, "Checkout button")
