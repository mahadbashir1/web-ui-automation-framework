from __future__ import annotations

from decimal import Decimal

from playwright.sync_api import Page

from framework.pages.base_page import BasePage
from framework.utils.helpers import parse_money


class ProductDetailsPage(BasePage):
    path = "/products/"
    root_test_id = "product-details-page"

    def __init__(self, page: Page, base_url: str) -> None:
        super().__init__(page, base_url)
        self.title_heading = page.get_by_test_id("product-title")
        self.price_label = page.get_by_test_id("product-price")
        self.sku_label = page.get_by_test_id("product-sku")
        self.stock_label = page.get_by_test_id("product-stock")
        self.quantity_input = page.get_by_test_id("quantity-input")
        self.add_to_cart_button = page.get_by_test_id("add-to-cart-button")
        self.back_link = page.get_by_test_id("back-to-products")

    def open_by_id(self, product_id: int) -> ProductDetailsPage:
        self.path = f"/products/{product_id}"
        return self.open()

    def name(self) -> str:
        return self.text_of(self.title_heading)

    def price(self) -> Decimal:
        return parse_money(self.text_of(self.price_label))

    def sku(self) -> str:
        return self.text_of(self.sku_label)

    def set_quantity(self, quantity: int) -> ProductDetailsPage:
        self.fill(self.quantity_input, str(quantity), "Quantity field")
        return self

    def add_to_cart(self) -> None:
        self.click(self.add_to_cart_button, "Add to cart button")
