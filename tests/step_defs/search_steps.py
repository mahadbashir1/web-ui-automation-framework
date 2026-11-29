"""Search, filter, sort and catalogue steps (see tests/features/search.feature)."""

from __future__ import annotations

from decimal import Decimal

from playwright.sync_api import expect
from pytest_bdd import parsers, then, when

from framework.core.context import ScenarioContext
from framework.data import TestDataManager
from framework.pages.shop_app import ShopApp
from framework.utils.reporting import attach_json


@when(parsers.re(r'I search for "(?P<term>[^"]*)"'))
def search_for(shop: ShopApp, term: str) -> None:
    shop.products_page.search(term)


@when(parsers.parse('I search using the "{key}" search term from the Excel workbook'))
def search_from_excel(shop: ShopApp, test_data: TestDataManager, ctx: ScenarioContext, key: str) -> None:
    ctx.search = test_data.get("search_terms", key, source="excel")
    shop.products_page.search(ctx.search["term"])


@then(parsers.parse("the result count should be {count:d}"))
def result_count_is(shop: ShopApp, count: int) -> None:
    expect(shop.products_page.result_count_label).to_have_text(f"{count} product{'' if count == 1 else 's'} found")
    assert shop.products_page.product_cards.count() == count


@then(parsers.parse('the search results should contain "{product}"'))
def results_contain(shop: ShopApp, product: str) -> None:
    names = shop.products_page.product_names()
    assert product in names, f"'{product}' not found in results: {names}"


@then("the results should match the expectations for that search term")
def results_match_excel(shop: ShopApp, ctx: ScenarioContext) -> None:
    expected = ctx.search
    count = int(expected["expected_count"])
    result_count_is(shop, count)
    if count == 0:
        expect(shop.products_page.no_results).to_be_visible()
    else:
        results_contain(shop, expected["expected_product"])
    # Every result must actually contain the term (name or description)
    term = expected["term"].lower()
    for card in shop.products_page.product_cards.all():
        assert term in card.inner_text().lower(), f"Result does not match '{term}': {card.inner_text()}"


@when(parsers.parse('I filter products by the "{category}" category'))
def filter_by_category(shop: ShopApp, category: str) -> None:
    shop.products_page.filter_by_category(category)


@then(parsers.parse('only "{category}" products should be listed'))
def only_category_listed(shop: ShopApp, category: str) -> None:
    categories = shop.products_page.product_categories()
    assert categories, "No products are listed"
    assert set(categories) == {category}, f"Unexpected categories: {sorted(set(categories))}"


@then(parsers.parse('the number of products should match the "{category}" row in the categories CSV'))
def count_matches_csv(shop: ShopApp, test_data: TestDataManager, category: str) -> None:
    row = test_data.get_all("categories", source="csv", category=category)[0]
    assert shop.products_page.result_count() == int(row["expected_count"])
    assert row["sample_product"] in shop.products_page.product_names()


@when(parsers.parse('I sort products by "{option}"'))
def sort_products(shop: ShopApp, option: str) -> None:
    shop.products_page.sort_by(option)


@then(parsers.parse("the products should be sorted by {field} in {direction} order"))
def products_sorted(shop: ShopApp, field: str, direction: str) -> None:
    page = shop.products_page
    values: list = [n.lower() for n in page.product_names()] if field == "name" else page.product_prices()
    expected = sorted(values, reverse=direction == "descending")
    assert len(values) > 1, "Need at least two products to verify sorting"
    assert values == expected, f"Products are not sorted by {field} {direction}: {values}"


@then(parsers.parse('every product shown should match the "{table}" table'))
def products_match_database(shop: ShopApp, test_data: TestDataManager, table: str) -> None:
    expected = {row["name"]: Decimal(row["price"]) for row in test_data.get_all(table, source="database")}
    page = shop.products_page
    actual = dict(zip(page.product_names(), page.product_prices(), strict=True))
    attach_json(
        {"database": {k: str(v) for k, v in expected.items()}, "ui": {k: str(v) for k, v in actual.items()}},
        "UI vs database catalogue",
    )
    missing = sorted(set(expected) - set(actual))
    unexpected = sorted(set(actual) - set(expected))
    wrong_price = {
        n: (str(actual[n]), str(expected[n])) for n in actual.keys() & expected.keys() if actual[n] != expected[n]
    }
    assert not missing, f"Products in the database but not in the UI: {missing}"
    assert not unexpected, f"Products in the UI but not in the database: {unexpected}"
    assert not wrong_price, f"Price mismatches (ui, db): {wrong_price}"
