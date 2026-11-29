from __future__ import annotations

from playwright.sync_api import Page

from framework.pages.base_page import BasePage
from framework.utils.helpers import to_bool


class ContactPage(BasePage):
    path = "/contact"
    root_test_id = "contact-page"

    def __init__(self, page: Page, base_url: str) -> None:
        super().__init__(page, base_url)
        self.name_input = page.get_by_test_id("contact-name-input")
        self.email_input = page.get_by_test_id("contact-email-input")
        self.subject_select = page.get_by_test_id("contact-subject-select")
        self.message_input = page.get_by_test_id("contact-message-input")
        self.newsletter_checkbox = page.get_by_test_id("newsletter-checkbox")
        self.submit_button = page.get_by_test_id("contact-submit-button")
        self.success_banner = page.get_by_test_id("contact-success")
        self.reference_label = page.get_by_test_id("contact-reference")
        self.newsletter_confirmation = page.get_by_test_id("newsletter-confirmation")

    def fill_form(
        self, name: str, email: str, subject: str, message: str, newsletter: bool | str = False
    ) -> ContactPage:
        self.fill(self.name_input, name, "Name field")
        self.fill(self.email_input, email, "Email field")
        self.select(self.subject_select, subject, "Subject dropdown")
        self.fill(self.message_input, message, "Message field")
        self.set_checked(self.newsletter_checkbox, to_bool(newsletter), "Newsletter checkbox")
        return self

    def fill_from_record(self, record: dict[str, str]) -> ContactPage:
        return self.fill_form(
            record.get("name", ""),
            record.get("email", ""),
            record.get("subject", ""),
            record.get("message", ""),
            record.get("newsletter", "false"),
        )

    def submit(self) -> None:
        self.click(self.submit_button, "Send message button")

    def success_text(self) -> str:
        return self.text_of(self.success_banner)

    def reference(self) -> str:
        return self.text_of(self.reference_label)

    def field_error(self, field: str) -> str:
        return self.text_of(self.page.get_by_test_id(f"error-{field}"))
