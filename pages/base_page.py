from playwright.sync_api import Page


class BasePage:
    """Deliberately thin -- Playwright's own locators/expect() auto-wait and
    retry, so no hand-rolled polling helpers are needed here."""

    def __init__(self, page: Page, base_url: str) -> None:
        self.page = page
        self.base_url = base_url

    def goto(self, path: str) -> None:
        self.page.goto(f"{self.base_url}{path}")
