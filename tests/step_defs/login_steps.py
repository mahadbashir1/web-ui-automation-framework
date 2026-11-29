"""Login-specific steps (see tests/features/login.feature)."""

from __future__ import annotations

from playwright.sync_api import expect
from pytest_bdd import parsers, then, when

from framework.core.context import ScenarioContext
from framework.data import TestDataManager
from framework.pages.shop_app import ShopApp
from framework.utils.reporting import attach_text, step


@when(parsers.re(r'I log in with username "(?P<username>[^"]*)" and password "(?P<password>[^"]*)"'))
def log_in_with(shop: ShopApp, username: str, password: str) -> None:
    shop.login_page.login(username, password)


@then(parsers.parse('I should see the login error "{message}"'))
def login_error_shown(shop: ShopApp, message: str) -> None:
    expect(shop.login_page.error_message).to_have_text(message)


@when(parsers.parse('I attempt to log in with every credential set in the "{sheet}" sheet'))
def attempt_all_invalid_logins(shop: ShopApp, test_data: TestDataManager, ctx: ScenarioContext, sheet: str) -> None:
    """Data-driven loop: one login attempt per Excel row, results kept for the Then step."""
    attempts = []
    for row in test_data.get_all(sheet, source="excel"):
        with step(f"Attempt '{row['key']}': {row['description']}"):
            shop.login_page.open()
            shop.login_page.login(row["username"], row["password"])
            expect(shop.login_page.error_message).to_be_visible()
            attempts.append({**row, "actual_error": shop.login_page.error_text()})
    ctx.login_attempts = attempts


@then("each attempt should show its expected error message")
def each_attempt_has_expected_error(ctx: ScenarioContext) -> None:
    attempts = ctx.login_attempts
    report = "\n".join(
        f"{'PASS' if a['actual_error'] == a['expected_error'] else 'FAIL'} | {a['key']:<15} | "
        f"expected: {a['expected_error']} | actual: {a['actual_error']}"
        for a in attempts
    )
    attach_text(report, "Login attempts (Excel data)")
    failures = [a for a in attempts if a["actual_error"] != a["expected_error"]]
    assert attempts, "The Excel sheet contained no rows"
    assert not failures, f"{len(failures)} of {len(attempts)} attempts showed an unexpected error:\n{report}"
