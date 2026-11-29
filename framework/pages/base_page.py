"""Base class for every page object.

Responsibilities kept here (and *only* here):
    * building URLs from the configured base URL
    * waiting until a page is really loaded
    * logging + Allure sub-steps for every user action (with password masking)
    * shared components that appear on every page (header, toast)

Concrete pages only describe *what* the user can do on that page.
"""

from __future__ import annotations

from typing import Self

from playwright.sync_api import Locator, Page, expect

from framework.pages.components.header import HeaderComponent
from framework.pages.components.toast import ToastComponent
from framework.utils.helpers import mask
from framework.utils.logger import get_logger
from framework.utils.reporting import attach_png, step


class BasePage:
    #: URL path of the page, relative to the base URL (e.g. "/login")
    path: str = "/"
    #: data-testid of an element that is only present once the page has rendered
    root_test_id: str | None = None

    def __init__(self, page: Page, base_url: str) -> None:
        self.page = page
        self.base_url = base_url.rstrip("/")
        self.log = get_logger(self.__class__.__name__)
        self.header = HeaderComponent(page)
        self.toast = ToastComponent(page)

    # ------------------------------------------------------------ navigation
    @property
    def url(self) -> str:
        return f"{self.base_url}{self.path}"

    def open(self, query: str = "") -> Self:
        target = f"{self.url}{'?' + query if query else ''}"
        with step(f"Open {self.__class__.__name__} ({target})"):
            self.log.info("Navigate to %s", target)
            self.page.goto(target)
            return self.wait_until_loaded()

    def wait_until_loaded(self) -> Self:
        if self.root_test_id:
            expect(self.page.get_by_test_id(self.root_test_id)).to_be_visible()
        return self

    def is_displayed(self) -> bool:
        return bool(self.root_test_id) and self.page.get_by_test_id(self.root_test_id).is_visible()

    @property
    def current_url(self) -> str:
        return self.page.url

    @property
    def title(self) -> str:
        return self.page.title()

    # --------------------------------------------------------- element utils
    def by_test_id(self, test_id: str) -> Locator:
        return self.page.get_by_test_id(test_id)

    def click(self, locator: Locator, description: str) -> None:
        with step(f"Click {description}"):
            self.log.info("Click %s", description)
            locator.click()

    def fill(self, locator: Locator, value: str, description: str, *, secret: bool = False) -> None:
        shown = mask(value) if secret else value
        with step(f"Type '{shown}' into {description}"):
            self.log.info("Fill %s with '%s'", description, shown)
            locator.fill(value)

    def select(self, locator: Locator, label: str, description: str) -> None:
        with step(f"Select '{label}' in {description}"):
            self.log.info("Select '%s' in %s", label, description)
            locator.select_option(label=label) if label else locator.select_option(index=0)

    def set_checked(self, locator: Locator, checked: bool, description: str) -> None:
        with step(f"{'Check' if checked else 'Uncheck'} {description}"):
            self.log.info("%s %s", "Check" if checked else "Uncheck", description)
            locator.set_checked(checked)

    def text_of(self, locator: Locator) -> str:
        return locator.inner_text().strip()

    def texts_of(self, locator: Locator) -> list[str]:
        return [t.strip() for t in locator.all_inner_texts()]

    def screenshot(self, name: str = "Screenshot", full_page: bool = True) -> bytes:
        image = self.page.screenshot(full_page=full_page)
        attach_png(image, name)
        return image
