"""Transient notification ("toast") shown after asynchronous actions."""

from __future__ import annotations

from playwright.sync_api import Page, expect


class ToastComponent:
    def __init__(self, page: Page) -> None:
        self.root = page.get_by_test_id("toast")

    def wait_for_message(self, contains: str) -> str:
        expect(self.root).to_be_visible()
        expect(self.root).to_contain_text(contains)
        return self.root.inner_text().strip()
