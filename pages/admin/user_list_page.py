from playwright.sync_api import Page, expect

from pages.base_page import BasePage
from pages.oxd_locators import group_input

USER_LIST_PATH = "/web/index.php/admin/viewSystemUsers"


class UserListPage(BasePage):
    def __init__(self, page: Page, base_url: str) -> None:
        super().__init__(page, base_url)
        self.add_button = page.get_by_role("button", name="Add")
        self.search_button = page.get_by_role("button", name="Search")
        self.rows = page.locator(".oxd-table-body .oxd-table-row")

    def open(self) -> None:
        self.goto(USER_LIST_PATH)
        expect(self.add_button).to_be_visible()

    def click_add(self) -> None:
        self.add_button.click()

    def search_by_username(self, username: str) -> None:
        group_input(self.page, "Username").fill(username)
        self.search_button.click()
        self.page.wait_for_load_state("networkidle")

    def is_user_listed(self, username: str) -> bool:
        return self.rows.filter(has_text=username).count() > 0

    def delete_user(self, username: str) -> None:
        row = self.rows.filter(has_text=username).first
        row.locator(".oxd-checkbox-input-icon").first.click()
        self.page.get_by_role("button", name="Delete Selected").click()
        self.page.get_by_role("button", name="Yes, Delete").click()
        self.page.wait_for_load_state("networkidle")
