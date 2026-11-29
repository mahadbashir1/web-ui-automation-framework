from __future__ import annotations

from playwright.sync_api import Page

from framework.pages.base_page import BasePage


class LoginPage(BasePage):
    path = "/login"
    root_test_id = "login-page"

    def __init__(self, page: Page, base_url: str) -> None:
        super().__init__(page, base_url)
        self.username_input = page.get_by_test_id("username-input")
        self.password_input = page.get_by_test_id("password-input")
        self.login_button = page.get_by_test_id("login-button")
        self.error_message = page.get_by_test_id("login-error")
        self.logout_message = page.get_by_test_id("logout-message")

    def enter_username(self, username: str) -> LoginPage:
        self.fill(self.username_input, username, "Username field")
        return self

    def enter_password(self, password: str) -> LoginPage:
        self.fill(self.password_input, password, "Password field", secret=True)
        return self

    def submit(self) -> None:
        self.click(self.login_button, "Login button")

    def login(self, username: str, password: str) -> None:
        """Fill both fields and submit. The caller decides which page to expect next."""
        self.enter_username(username).enter_password(password).submit()

    def error_text(self) -> str:
        return self.text_of(self.error_message)
