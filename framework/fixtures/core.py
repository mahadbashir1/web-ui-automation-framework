"""Core fixtures: configuration, the application under test and the browser page.

Browser lifecycle (launch, context per test, cross-browser selection, tracing,
video) is delegated to the official ``pytest-playwright`` plugin; this module
only *configures* it from our settings, so all of its CLI options keep working:

    pytest --browser firefox --headed --slowmo 200 --tracing retain-on-failure
"""

from __future__ import annotations

import os

import pytest
from playwright.sync_api import Page, expect

from framework.config import Settings, load_settings
from framework.core.app_server import LocalAppServer
from framework.core.context import ScenarioContext
from framework.pages.shop_app import ShopApp
from framework.utils.logger import configure_logging, get_logger

log = get_logger("Fixtures")

SETTINGS_KEY = pytest.StashKey[Settings]()
CONSOLE_KEY = pytest.StashKey[list]()


def pytest_addoption(parser: pytest.Parser) -> None:
    group = parser.getgroup("qa-framework", "Web UI framework options")
    group.addoption(
        "--env",
        action="store",
        default=None,
        help="Configuration environment (config/environments/<env>.yaml). Default: $TEST_ENV or 'local'",
    )
    group.addoption(
        "--screenshot-policy",
        action="store",
        default=None,
        choices=["on_failure", "every_step", "end_of_scenario", "never"],
        help="When to attach screenshots to the Allure report",
    )
    group.addoption(
        "--data-source",
        action="store",
        default=None,
        help="Default test-data source (excel, database, redis, json, csv)",
    )


def pytest_configure(config: pytest.Config) -> None:
    environ = {}
    if config.getoption("--screenshot-policy", default=None):
        environ["SCREENSHOT_POLICY"] = config.getoption("--screenshot-policy")
    if config.getoption("--data-source", default=None):
        environ["DATA_SOURCE"] = config.getoption("--data-source")
    settings = load_settings(config.getoption("--env", default=None), {**os.environ, **environ})
    config.stash[SETTINGS_KEY] = settings
    configure_logging(settings.log_level, settings.log_file)
    expect.set_options(timeout=settings.expect_timeout_ms)


def get_settings(config: pytest.Config) -> Settings:
    return config.stash[SETTINGS_KEY]


@pytest.fixture(scope="session")
def settings(pytestconfig: pytest.Config) -> Settings:
    """The resolved framework configuration for this run."""
    return get_settings(pytestconfig)


@pytest.fixture(scope="session")
def app_url(settings: Settings, pytestconfig: pytest.Config):
    """URL of the application under test.

    Priority: ``--base-url`` CLI option > bundled demo app (start_local_app) > config base_url.
    """
    cli_base_url = pytestconfig.getoption("base_url", default=None)
    if cli_base_url:
        yield cli_base_url.rstrip("/")
        return
    if not settings.start_local_app:
        yield settings.base_url
        return

    from demo_app import create_app

    server = LocalAppServer(create_app(), settings.app_host, settings.app_port).start()
    try:
        yield server.url
    finally:
        server.stop()


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args: dict, settings: Settings, app_url: str, pytestconfig) -> dict:
    """Extend pytest-playwright's context options with values from our configuration."""
    args = {
        **browser_context_args,
        "base_url": app_url,
        "locale": settings.locale,
        "timezone_id": settings.timezone_id,
    }
    if not pytestconfig.getoption("--device", default=None):
        args["viewport"] = settings.viewport  # a --device profile defines its own viewport
    return args


@pytest.fixture
def configured_page(page: Page, settings: Settings, request: pytest.FixtureRequest) -> Page:
    """pytest-playwright's ``page`` with our timeouts and browser-console capture."""
    page.set_default_timeout(settings.default_timeout_ms)
    page.set_default_navigation_timeout(settings.navigation_timeout_ms)
    console: list[str] = []
    page.on("console", lambda msg: console.append(f"[{msg.type}] {msg.text}"))
    page.on("pageerror", lambda err: console.append(f"[pageerror] {err}"))
    request.node.stash[CONSOLE_KEY] = console
    return page


@pytest.fixture
def shop(configured_page: Page, app_url: str) -> ShopApp:
    """Entry point to all page objects of the application under test."""
    return ShopApp(configured_page, app_url)


@pytest.fixture
def ctx() -> ScenarioContext:
    """Fresh key/value store shared by the steps of one scenario.

    (Named ``ctx`` because ``context`` is pytest-playwright's BrowserContext fixture.)
    """
    return ScenarioContext()
