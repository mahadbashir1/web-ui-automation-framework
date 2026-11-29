"""Steps shared by every feature: navigation, authentication and generic assertions."""

from __future__ import annotations

from playwright.sync_api import expect
from pytest_bdd import given, parsers, then, when

from framework.core.context import ScenarioContext
from framework.data import TestDataManager
from framework.pages.shop_app import ShopApp

# Pages that redirect anonymous users / empty carts, keyed by Gherkin name
PAGE_PATHS = {
    "products": "/products",
    "cart": "/cart",
    "checkout": "/checkout",
    "login": "/login",
    "contact": "/contact",
}


def login_as(
    shop: ShopApp, test_data: TestDataManager, ctx: ScenarioContext, user_key: str, source: str | None = None
) -> None:
    """Load a user record from any data source and submit the login form."""
    user = test_data.get("users", user_key, source=source)
    ctx.user = user
    if not shop.login_page.is_displayed():
        shop.login_page.open()
    shop.login_page.login(user["username"], user["password"])


# ------------------------------------------------------------------ navigation
@given(parsers.parse("I am on the {page_name} page"))
def open_page(shop: ShopApp, page_name: str) -> None:
    shop.page_by_name(page_name).open()


@when(parsers.parse("I navigate directly to the {page_name} page"))
def navigate_directly(shop: ShopApp, page_name: str) -> None:
    shop.page.goto(f"{shop.base_url}{PAGE_PATHS[page_name]}")


@then(parsers.parse("I should be on the {page_name} page"))
@then(parsers.parse("I should be redirected to the {page_name} page"))
def should_be_on_page(shop: ShopApp, page_name: str) -> None:
    shop.page_by_name(page_name).wait_until_loaded()


# -------------------------------------------------------------- authentication
@given(parsers.re(r'I am logged in as the "(?P<user_key>[^"]+)" user(?: from "(?P<source>[^"]+)")?'))
def logged_in_as(
    shop: ShopApp, test_data: TestDataManager, ctx: ScenarioContext, user_key: str, source: str | None
) -> None:
    login_as(shop, test_data, ctx, user_key, source)
    shop.products_page.wait_until_loaded()


@when(parsers.re(r'I log in as the "(?P<user_key>[^"]+)" user from "(?P<source>[^"]+)"'))
def log_in_from_source(
    shop: ShopApp, test_data: TestDataManager, ctx: ScenarioContext, user_key: str, source: str
) -> None:
    login_as(shop, test_data, ctx, user_key, source)


@given("I log out")
@when("I log out")
def log_out(shop: ShopApp) -> None:
    shop.login_page.header.logout()


@then(parsers.parse('the header should greet "{name}"'))
def header_greets(shop: ShopApp, name: str) -> None:
    expect(shop.products_page.header.greeting).to_contain_text(f"Hi, {name}")


@then("the header should greet the user's display name")
def header_greets_user(shop: ShopApp, ctx: ScenarioContext) -> None:
    expect(shop.products_page.header.greeting).to_contain_text(f"Hi, {ctx.user['display_name']}")


# ------------------------------------------------------------------- messages
@then(parsers.parse('I should see the "{message_key}" message'))
def should_see_message(shop: ShopApp, test_data: TestDataManager, message_key: str) -> None:
    expected = test_data.get("ui_messages", message_key, source="json")["text"]
    expect(shop.page.get_by_text(expected, exact=True)).to_be_visible()


@then(parsers.parse("the cart badge should show {count:d}"))
def cart_badge_shows(shop: ShopApp, count: int) -> None:
    expect(shop.products_page.header.cart_badge).to_have_text(str(count))
