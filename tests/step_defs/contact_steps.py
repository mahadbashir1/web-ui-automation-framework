"""Contact-form steps (see tests/features/contact.feature)."""

from __future__ import annotations

import re

from playwright.sync_api import expect
from pytest_bdd import parsers, then, when

from framework.core.context import ScenarioContext
from framework.data import TestDataManager
from framework.pages.shop_app import ShopApp

VALID_CONTACT = {
    "name": "Fatima Noor",
    "email": "fatima.noor@example.com",
    "subject": "General enquiry",
    "message": "Could you tell me when the yoga mats will be restocked?",
    "newsletter": "no",
}


@when("I fill in the contact form with:")
def fill_contact_table(shop: ShopApp, ctx: ScenarioContext, datatable: list[list[str]]) -> None:
    _, *rows = datatable  # first row is the "field | value" header
    ctx.contact = {field: value for field, value in rows}
    shop.contact_page.fill_from_record(ctx.contact)


@when(parsers.parse('I fill in the contact form with the "{key}" message from "{source}"'))
def fill_contact_from_source(
    shop: ShopApp, test_data: TestDataManager, ctx: ScenarioContext, key: str, source: str
) -> None:
    ctx.contact = test_data.get("contact_messages", key, source=source)
    shop.contact_page.fill_from_record(ctx.contact)


@when(parsers.re(r'I fill in the contact form with valid details except "(?P<field>[^"]+)" set to "(?P<value>[^"]*)"'))
def fill_contact_with_invalid_field(shop: ShopApp, ctx: ScenarioContext, field: str, value: str) -> None:
    ctx.contact = {**VALID_CONTACT, field: value}
    shop.contact_page.fill_from_record(ctx.contact)


@when("I submit the contact form")
def submit_contact(shop: ShopApp) -> None:
    shop.contact_page.submit()


@then(parsers.parse('I should see a contact confirmation for "{name}"'))
def contact_confirmed_for(shop: ShopApp, test_data: TestDataManager, name: str) -> None:
    banner = shop.contact_page.success_banner
    expect(banner).to_contain_text(f"Thanks, {name}!")
    expect(banner).to_contain_text(test_data.get("ui_messages", "contact_received", source="json")["text"])


@then("I should see a contact confirmation for the sender")
def contact_confirmed_for_sender(shop: ShopApp, test_data: TestDataManager, ctx: ScenarioContext) -> None:
    contact_confirmed_for(shop, test_data, ctx.contact["name"])


@then("a message reference number should be shown")
def reference_shown(shop: ShopApp) -> None:
    assert re.fullmatch(r"MSG-\d{4}", shop.contact_page.reference())


@then(parsers.parse("the newsletter confirmation should be {state}"))
def newsletter_state(shop: ShopApp, state: str) -> None:
    confirmation = shop.contact_page.newsletter_confirmation
    expect(confirmation).to_be_visible() if state == "shown" else expect(confirmation).to_have_count(0)


@then(parsers.parse('the contact form should show the error "{error}" for "{field}"'))
def contact_field_error(shop: ShopApp, error: str, field: str) -> None:
    expect(shop.contact_page.success_banner).to_have_count(0)
    assert shop.contact_page.field_error(field) == error
