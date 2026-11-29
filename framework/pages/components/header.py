"""Site header shown on every page (navigation, cart badge, greeting, logout)."""

from __future__ import annotations

from playwright.sync_api import Page

from framework.utils.helpers import parse_int
from framework.utils.reporting import step


class HeaderComponent:
    def __init__(self, page: Page) -> None:
        self.page = page
        self.root = page.get_by_test_id("header")
        self.cart_badge = self.root.get_by_test_id("cart-count")
        self.cart_link = self.root.get_by_test_id("nav-cart")
        self.products_link = self.root.get_by_test_id("nav-products")
        self.contact_link = self.root.get_by_test_id("nav-contact")
        self.logout_link = self.root.get_by_test_id("nav-logout")
        self.login_link = self.root.get_by_test_id("nav-login")
        self.greeting = self.root.get_by_test_id("user-greeting")
        self.premium_badge = self.root.get_by_test_id("premium-badge")

    def cart_count(self) -> int:
        return parse_int(self.cart_badge.inner_text()) if self.cart_badge.is_visible() else 0

    def greeting_text(self) -> str:
        return self.greeting.inner_text().strip()

    def is_logged_in(self) -> bool:
        return self.logout_link.is_visible()

    def open_cart(self) -> None:
        with step("Open the cart from the header"):
            self.cart_link.click()

    def open_products(self) -> None:
        with step("Open Products from the header"):
            self.products_link.click()

    def open_contact(self) -> None:
        with step("Open Contact from the header"):
            self.contact_link.click()

    def logout(self) -> None:
        with step("Log out"):
            self.logout_link.click()
