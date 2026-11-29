"""Allure integration hooks.

What ends up in the report for every scenario:
    * Gherkin steps (from allure-pytest-bdd) with nested page-object actions
    * Labels: epic, feature, severity, story, tags, browser
    * Screenshots according to ``reporting.screenshot_policy``
    * On failure: screenshot, page HTML and URL attached to the failing step
    * Browser console output; the scenario's log is attached as "log" by allure-pytest-bdd
    * Run-level files: environment.properties, categories.json, executor.json (CI)
"""

from __future__ import annotations

import os
import platform
import sys
from importlib.metadata import version
from pathlib import Path

import allure
import pytest

from framework.fixtures.core import CONSOLE_KEY, get_settings
from framework.utils.logger import get_logger
from framework.utils.reporting import (
    apply_tags_as_labels,
    attach_html,
    attach_png,
    attach_text,
    platform_summary,
    write_categories_file,
    write_environment_file,
    write_executor_file,
)

log = get_logger("Reporting")

#: Fixtures injected into step functions. allure-pytest-bdd records *every* step
#: argument as a step parameter; these are framework objects (and the scenario
#: context may hold credentials), so they are removed from the report.
HIDDEN_STEP_ARGS = {"shop", "test_data", "ctx", "settings", "page", "configured_page", "request", "app_url"}


def _page(request: pytest.FixtureRequest):
    """Return the Playwright page if the scenario uses one (API-only scenarios may not)."""
    if "configured_page" not in request.fixturenames:
        return None
    try:
        return request.getfixturevalue("configured_page")
    except Exception:  # noqa: BLE001 - reporting must never break a test
        return None


def _browser_name(request: pytest.FixtureRequest) -> str:
    try:
        return request.getfixturevalue("browser_name")
    except Exception:  # noqa: BLE001
        return "unknown"


def _safe_screenshot(page, name: str) -> None:
    try:
        attach_png(page.screenshot(full_page=True), name)
    except Exception as exc:  # noqa: BLE001
        log.warning("Could not capture screenshot '%s': %s", name, exc)


# ----------------------------------------------------------------- scenario
def pytest_bdd_before_scenario(request, feature, scenario) -> None:
    settings = get_settings(request.config)
    tags = set(scenario.tags) | set(feature.tags)
    apply_tags_as_labels(tags, settings.project_name)
    browser = _browser_name(request)
    device = request.config.getoption("--device", default=None) or "Desktop"
    # Parameters make results from different browsers/devices/OSes distinct when
    # CI merges them into one report (otherwise Allure would treat them as retries).
    allure.dynamic.parameter("browser", browser)
    allure.dynamic.parameter("device", device)
    allure.dynamic.parameter("os", platform.system())
    allure.dynamic.label("browser", browser)
    # Suites tab: <browser on device> -> <feature>, handy when CI merges several browsers
    allure.dynamic.parent_suite(f"{browser} ({device})")
    allure.dynamic.suite(feature.name)
    log.info("=== Scenario: %s [%s] ===", scenario.name, browser)


def pytest_bdd_after_scenario(request, feature, scenario) -> None:
    settings = get_settings(request.config)
    page = _page(request)
    if page is not None and settings.screenshot_policy == "end_of_scenario":
        _safe_screenshot(page, "Final state")
    console = request.node.stash.get(CONSOLE_KEY, None)
    if settings.attach_console_logs and console:
        attach_text("\n".join(console), "Browser console")


# --------------------------------------------------------------------- steps
def pytest_bdd_before_step(request, feature, scenario, step, step_func) -> None:
    log.info("%s %s", step.keyword, step.name)


@pytest.hookimpl(trylast=True)  # after allure-pytest-bdd has recorded the step parameters
def pytest_bdd_before_step_call(request, feature, scenario, step, step_func, step_func_args) -> None:
    if not HIDDEN_STEP_ARGS.intersection(step_func_args):
        return
    try:
        from allure_pytest_bdd.pytest_bdd_listener import PytestBDDListener
        from allure_pytest_bdd.steps import get_step_uuid

        listener = next(p for p in request.config.pluginmanager.get_plugins() if isinstance(p, PytestBDDListener))
        with listener.lifecycle.update_step(uuid=get_step_uuid(step)) as result:
            if result is not None:
                result.parameters = [p for p in result.parameters if p.name not in HIDDEN_STEP_ARGS]
    except Exception as exc:  # noqa: BLE001 - reporting must never break a test
        log.debug("Could not filter step parameters: %s", exc)


@pytest.hookimpl(tryfirst=True)  # run before allure closes the step so attachments nest inside it
def pytest_bdd_after_step(request, feature, scenario, step, step_func, step_func_args) -> None:
    if get_settings(request.config).screenshot_policy == "every_step":
        page = _page(request)
        if page is not None:
            _safe_screenshot(page, f"After: {step.keyword} {step.name}")


@pytest.hookimpl(tryfirst=True)
def pytest_bdd_step_error(request, feature, scenario, step, step_func, step_func_args, exception) -> None:
    settings = get_settings(request.config)
    log.error("Step failed: %s %s -> %s", step.keyword, step.name, exception)
    page = _page(request)
    if page is None or settings.screenshot_policy == "never":
        return
    _safe_screenshot(page, "Failure screenshot")
    try:
        attach_text(page.url, "Page URL at failure")
        if settings.attach_page_source_on_failure:
            attach_html(page.content(), "Page source at failure")
    except Exception as exc:  # noqa: BLE001
        log.warning("Could not capture page details: %s", exc)


# ------------------------------------------------------------------ session
def pytest_sessionfinish(session: pytest.Session, exitstatus: int) -> None:
    config = session.config
    alluredir = getattr(config.option, "allure_report_dir", None)
    if not alluredir or hasattr(config, "workerinput"):
        return
    settings = get_settings(config)
    results = Path(alluredir)
    browsers = config.getoption("--browser", default=None) or ["chromium"]
    channel = config.getoption("--browser-channel", default=None)
    write_environment_file(
        results,
        {
            "Project": settings.project_name,
            "Environment": settings.env,
            "Base.URL": "bundled demo app (started per run)" if settings.start_local_app else settings.base_url,
            "Browser": ", ".join(browsers) + (f" (channel: {channel})" if channel else ""),
            "Headless": str(not config.getoption("--headed", default=False)),
            "Device": config.getoption("--device", default=None) or "Desktop",
            "Platform": platform_summary(),
            "Python": sys.version.split()[0],
            "Playwright": version("playwright"),
            "pytest-bdd": version("pytest-bdd"),
            "Default.Data.Source": settings.data.default_source,
            "Database": settings.data.database_url.split("://")[0],
            "Screenshot.Policy": settings.screenshot_policy,
            "Parallel.Workers": str(getattr(config.option, "numprocesses", None) or 1),
            "CI": os.environ.get("GITHUB_ACTIONS", "false"),
            "Host.OS": platform.system(),
        },
    )
    write_categories_file(results)
    write_executor_file(results)
