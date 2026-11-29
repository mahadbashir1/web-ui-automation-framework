"""Facade that gives step definitions one object to reach every page.

Pages are created lazily and cached per scenario, so steps simply write
``shop.login_page.login(...)`` or ``shop.cart_page.total()``.
"""

from __future__ import annotations

from functools import cached_property

from playwright.sync_api import Page

from framework.pages.base_page import BasePage
from framework.pages.cart_page import CartPage
from framework.pages.checkout_page import CheckoutPage
from framework.pages.contact_page import ContactPage
from framework.pages.login_page import LoginPage
from framework.pages.order_confirmation_page import OrderConfirmationPage
from framework.pages.product_details_page import ProductDetailsPage
from framework.pages.products_page import ProductsPage


class ShopApp:
    def __init__(self, page: Page, base_url: str) -> None:
        self.page = page
        self.base_url = base_url

    @cached_property
    def login_page(self) -> LoginPage:
        return LoginPage(self.page, self.base_url)

    @cached_property
    def products_page(self) -> ProductsPage:
        return ProductsPage(self.page, self.base_url)

    @cached_property
    def product_details_page(self) -> ProductDetailsPage:
        return ProductDetailsPage(self.page, self.base_url)

    @cached_property
    def cart_page(self) -> CartPage:
        return CartPage(self.page, self.base_url)

    @cached_property
    def checkout_page(self) -> CheckoutPage:
        return CheckoutPage(self.page, self.base_url)

    @cached_property
    def order_confirmation_page(self) -> OrderConfirmationPage:
        return OrderConfirmationPage(self.page, self.base_url)

    @cached_property
    def contact_page(self) -> ContactPage:
        return ContactPage(self.page, self.base_url)

    def page_by_name(self, name: str) -> BasePage:
        """Resolve Gherkin page names such as 'login', 'products' or 'order confirmation'."""
        attribute = name.strip().lower().replace(" ", "_") + "_page"
        try:
            return getattr(self, attribute)
        except AttributeError:
            raise ValueError(f"Unknown page '{name}'") from None
