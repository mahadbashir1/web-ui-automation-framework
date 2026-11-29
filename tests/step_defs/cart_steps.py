"""Shopping-cart steps (see tests/features/cart.feature)."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

from pytest_bdd import given, parsers, then, when

from framework.core.context import ScenarioContext
from framework.pages.shop_app import ShopApp

CENT = Decimal("0.01")


def _on_cart_page(shop: ShopApp):
    cart = shop.cart_page
    if not cart.is_displayed():
        shop.products_page.header.open_cart()
        cart.wait_until_loaded()
    return cart


def _add_from_list(shop: ShopApp, product: str) -> None:
    products = shop.products_page
    if not products.is_displayed():
        products.open()
    products.add_to_cart(product)


@given(parsers.parse('the cart contains "{product}"'))
@when(parsers.parse('I add "{product}" to the cart'))
def add_product(shop: ShopApp, product: str) -> None:
    _add_from_list(shop, product)


@when("I add the following products to the cart:")
def add_products_table(shop: ShopApp, datatable: list[list[str]]) -> None:
    header, *rows = datatable
    column = header.index("product")
    for row in rows:
        _add_from_list(shop, row[column])


@when("I open the cart")
def open_cart(shop: ShopApp) -> None:
    _on_cart_page(shop)


@when(parsers.parse('I open the product "{product}"'))
def open_product(shop: ShopApp, ctx: ScenarioContext, product: str) -> None:
    shop.products_page.open_product(product)
    details = shop.product_details_page.wait_until_loaded()
    ctx.unit_price = details.price()


@when(parsers.parse("I add {quantity:d} units to the cart from the details page"))
def add_units_from_details(shop: ShopApp, quantity: int) -> None:
    shop.product_details_page.set_quantity(quantity).add_to_cart()
    shop.cart_page.wait_until_loaded()


@when(parsers.parse('I remove "{product}" from the cart'))
def remove_product(shop: ShopApp, product: str) -> None:
    _on_cart_page(shop).remove(product)


@then(parsers.parse('the cart should contain "{product}"'))
def cart_contains(shop: ShopApp, product: str) -> None:
    names = _on_cart_page(shop).item_names()
    assert product in names, f"'{product}' not in cart: {names}"


@then(parsers.parse('the cart should contain {quantity:d} units of "{product}"'))
def cart_contains_units(shop: ShopApp, quantity: int, product: str) -> None:
    assert _on_cart_page(shop).quantity_of(product) == quantity


@then(parsers.parse('the line total for "{product}" should be {quantity:d} times its unit price'))
def line_total_is(shop: ShopApp, ctx: ScenarioContext, product: str, quantity: int) -> None:
    line = next(line for line in _on_cart_page(shop).lines() if line.name == product)
    assert line.price == ctx.unit_price
    assert line.total == (ctx.unit_price * quantity).quantize(CENT)


@then("the cart subtotal should equal the sum of the line totals")
def subtotal_is_sum(shop: ShopApp) -> None:
    cart = _on_cart_page(shop)
    assert cart.subtotal() == sum((line.total for line in cart.lines()), Decimal("0"))


@then(parsers.parse('the shipping charge should be "{value}"'))
def shipping_is(shop: ShopApp, value: str) -> None:
    assert _on_cart_page(shop).shipping_text() == value


@then("the cart total should equal subtotal minus discount plus shipping")
def total_is_correct(shop: ShopApp) -> None:
    cart = _on_cart_page(shop)
    assert cart.total() == cart.subtotal() - cart.discount() + cart.shipping()


@then(parsers.parse("a premium discount of {percent:d}% should be applied"))
def premium_discount_applied(shop: ShopApp, percent: int) -> None:
    cart = _on_cart_page(shop)
    expected = (cart.subtotal() * Decimal(percent) / 100).quantize(CENT, rounding=ROUND_HALF_UP)
    assert cart.discount() == expected, f"Expected discount {expected}, got {cart.discount()}"
