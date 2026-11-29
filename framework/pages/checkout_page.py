from __future__ import annotations

from decimal import Decimal

from playwright.sync_api import Locator, Page

from framework.pages.base_page import BasePage
from framework.utils.helpers import parse_money

# Maps data-file field names to the data-testid of the matching input
FIELD_INPUTS = {
    "first_name": "first-name-input",
    "last_name": "last-name-input",
    "email": "email-input",
    "address": "address-input",
    "city": "city-input",
    "postal_code": "postal-code-input",
    "card_number": "card-number-input",
}


class CheckoutPage(BasePage):
    path = "/checkout"
    root_test_id = "checkout-page"

    def __init__(self, page: Page, base_url: str) -> None:
        super().__init__(page, base_url)
        self.country_select = page.get_by_test_id("country-select")
        self.card_radio = page.get_by_test_id("payment-card-radio")
        self.cod_radio = page.get_by_test_id("payment-cod-radio")
        self.card_fields = page.get_by_test_id("card-fields")
        self.place_order_button = page.get_by_test_id("place-order-button")
        self.error_summary = page.get_by_test_id("checkout-error-summary")
        self.summary_total_label = page.get_by_test_id("summary-total")

    def input_for(self, field: str) -> Locator:
        try:
            return self.page.get_by_test_id(FIELD_INPUTS[field])
        except KeyError:
            raise ValueError(f"Unknown checkout field '{field}'. Known: {sorted(FIELD_INPUTS)}") from None

    def fill_field(self, field: str, value: str) -> CheckoutPage:
        self.fill(self.input_for(field), value, f"'{field}' field", secret=field == "card_number")
        return self

    def select_country(self, country: str) -> CheckoutPage:
        self.select(self.country_select, country, "Country dropdown")
        return self

    def choose_payment(self, method: str, card_number: str = "") -> CheckoutPage:
        """``method`` is 'card' or 'cod'."""
        if method == "cod":
            self.click(self.cod_radio, "'Cash on delivery' option")
        else:
            self.click(self.card_radio, "'Credit card' option")
            self.fill_field("card_number", card_number)
        return self

    def fill_customer_details(self, customer: dict[str, str]) -> CheckoutPage:
        """Fill the whole form from a data record (Excel row, DB row, Redis hash...)."""
        for field in ("first_name", "last_name", "email", "address", "city", "postal_code"):
            self.fill_field(field, customer.get(field, ""))
        self.select_country(customer.get("country", ""))
        self.choose_payment(customer.get("payment_method", "card"), customer.get("card_number", ""))
        return self

    def place_order(self) -> None:
        self.click(self.place_order_button, "Place order button")

    def field_error(self, field: str) -> str:
        return self.text_of(self.page.get_by_test_id(f"error-{field.replace('_', '-')}"))

    def summary_total(self) -> Decimal:
        return parse_money(self.text_of(self.summary_total_label))

    def is_card_section_visible(self) -> bool:
        return self.card_fields.is_visible()
