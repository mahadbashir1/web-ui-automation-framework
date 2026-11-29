from __future__ import annotations

from decimal import Decimal

from playwright.sync_api import Locator, Page

from framework.pages.base_page import BasePage
from framework.utils.helpers import parse_int, parse_money
from framework.utils.reporting import step

SORT_LABELS = {
    "name ascending": "Name (A to Z)",
    "name descending": "Name (Z to A)",
    "price ascending": "Price (low to high)",
    "price descending": "Price (high to low)",
}


class ProductsPage(BasePage):
    path = "/products"
    root_test_id = "products-page"

    def __init__(self, page: Page, base_url: str) -> None:
        super().__init__(page, base_url)
        self.search_input = page.get_by_test_id("search-input")
        self.search_button = page.get_by_test_id("search-button")
        self.category_filter = page.get_by_test_id("category-filter")
        self.sort_select = page.get_by_test_id("sort-select")
        self.result_count_label = page.get_by_test_id("result-count")
        self.product_cards = page.get_by_test_id("product-card")
        self.no_results = page.get_by_test_id("no-results")

    # ---------------------------------------------------------------- actions
    def search(self, term: str) -> ProductsPage:
        self.fill(self.search_input, term, "Search box")
        self.click(self.search_button, "Search button")
        return self.wait_until_loaded()

    def filter_by_category(self, category: str) -> ProductsPage:
        self.select(self.category_filter, category, "Category filter")
        self.click(self.search_button, "Search button")
        return self.wait_until_loaded()

    def sort_by(self, option: str) -> ProductsPage:
        """``option`` is either a visible label or a friendly alias such as 'price ascending'."""
        label = SORT_LABELS.get(option.lower(), option)
        with self.page.expect_navigation():
            self.select(self.sort_select, label, "Sort dropdown")
        return self.wait_until_loaded()

    def card(self, product_name: str) -> Locator:
        return self.product_cards.filter(
            has=self.page.get_by_test_id("product-name").get_by_text(product_name, exact=True)
        )

    def add_to_cart(self, product_name: str) -> ProductsPage:
        with step(f"Add '{product_name}' to the cart"):
            self.log.info("Add '%s' to cart", product_name)
            self.card(product_name).get_by_test_id("add-to-cart-button").click()
            # The request is asynchronous - wait for the confirmation toast.
            self.toast.wait_for_message(f"{product_name} added to cart")
        return self

    def open_product(self, product_name: str) -> None:
        self.click(self.card(product_name).get_by_test_id("product-name"), f"product '{product_name}'")

    # ---------------------------------------------------------------- queries
    def result_count(self) -> int:
        return parse_int(self.text_of(self.result_count_label))

    def product_names(self) -> list[str]:
        return self.texts_of(self.product_cards.get_by_test_id("product-name"))

    def product_prices(self) -> list[Decimal]:
        return [parse_money(p) for p in self.texts_of(self.product_cards.get_by_test_id("product-price"))]

    def product_categories(self) -> list[str]:
        return [c.title() for c in self.texts_of(self.product_cards.get_by_test_id("product-category"))]

    def price_of(self, product_name: str) -> Decimal:
        return parse_money(self.text_of(self.card(product_name).get_by_test_id("product-price")))

    def selected_category(self) -> str:
        return self.category_filter.input_value()

    def search_term(self) -> str:
        return self.search_input.input_value()
