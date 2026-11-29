"""Checkout steps (see tests/features/checkout.feature)."""

from __future__ import annotations

import re

from playwright.sync_api import expect
from pytest_bdd import parsers, then, when

from framework.core.context import ScenarioContext
from framework.data import TestDataManager
from framework.pages.shop_app import ShopApp
from tests.step_defs.cart_steps import _on_cart_page


@when("I proceed to checkout")
def proceed_to_checkout(shop: ShopApp, ctx: ScenarioContext) -> None:
    cart = _on_cart_page(shop)
    ctx.cart_total = cart.total()
    cart.proceed_to_checkout()
    shop.checkout_page.wait_until_loaded()


@when(parsers.parse('I fill in the checkout form with the "{customer_key}" customer from "{source}"'))
def fill_checkout_form(
    shop: ShopApp, test_data: TestDataManager, ctx: ScenarioContext, customer_key: str, source: str
) -> None:
    ctx.customer = test_data.get("checkout_customers", customer_key, source=source)
    shop.checkout_page.fill_customer_details(ctx.customer)


@when(parsers.parse('I replace one field with the "{case}" value from the "{sheet}" sheet'))
def apply_invalid_value(shop: ShopApp, test_data: TestDataManager, ctx: ScenarioContext, case: str, sheet: str) -> None:
    ctx.invalid = test_data.get(sheet, case, source="excel")
    shop.checkout_page.fill_field(ctx.invalid["field"], ctx.invalid["value"])


@when(parsers.parse('I choose to pay by "{method}"'))
def choose_payment(shop: ShopApp, method: str) -> None:
    shop.checkout_page.choose_payment(method)


@when("I place the order")
def place_order(shop: ShopApp) -> None:
    shop.checkout_page.place_order()


@then("I should see the order confirmation")
def order_confirmed(shop: ShopApp, test_data: TestDataManager, ctx: ScenarioContext) -> None:
    confirmation = shop.order_confirmation_page.wait_until_loaded()
    expected = test_data.get("ui_messages", "order_confirmed", source="json")["text"]
    expect(confirmation.heading).to_have_text(expected)
    ctx.order_number = confirmation.order_number()
    assert re.fullmatch(r"ORD-\d{6}", ctx.order_number), f"Bad order number {ctx.order_number}"


@then("the order total should equal the cart total")
def order_total_matches(shop: ShopApp, ctx: ScenarioContext) -> None:
    assert shop.order_confirmation_page.total() == ctx.cart_total


@then("the confirmation should show the customer's email")
def confirmation_email(shop: ShopApp, ctx: ScenarioContext) -> None:
    expect(shop.order_confirmation_page.email_label).to_have_text(ctx.customer["email"])


@then(parsers.parse('the payment method should be "{payment}"'))
def payment_method_is(shop: ShopApp, payment: str) -> None:
    expect(shop.order_confirmation_page.payment_label).to_have_text(payment)


@then("the checkout form should show the expected validation error")
def validation_error_shown(shop: ShopApp, ctx: ScenarioContext) -> None:
    checkout = shop.checkout_page
    expect(checkout.error_summary).to_be_visible()
    assert checkout.field_error(ctx.invalid["field"]) == ctx.invalid["expected_error"]


@then(parsers.parse("the card number field should be {state}"))
def card_field_state(shop: ShopApp, state: str) -> None:
    fields = shop.checkout_page.card_fields
    expect(fields).to_be_visible() if state == "visible" else expect(fields).to_be_hidden()
