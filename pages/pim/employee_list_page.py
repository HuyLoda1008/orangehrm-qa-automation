from playwright.sync_api import Locator, Page, expect

from pages.base_page import BasePage
from pages.oxd_locators import fill_autocomplete

EMPLOYEE_LIST_PATH = "/web/index.php/pim/viewEmployeeList"


class EmployeeListPage(BasePage):
    def __init__(self, page: Page, base_url: str) -> None:
        super().__init__(page, base_url)
        self.add_button = page.get_by_role("button", name="Add")
        self.search_button = page.get_by_role("button", name="Search")
        self.rows = page.locator(".oxd-table-body .oxd-table-row")

    def open(self) -> None:
        self.goto(EMPLOYEE_LIST_PATH)
        expect(self.add_button).to_be_visible()

    def click_add(self) -> None:
        self.add_button.click()

    def search_by_name(self, first_name: str, full_name: str) -> None:
        """Employee Name is an autocomplete, not a free-text filter -- typing
        without selecting a suggestion silently returns zero rows (verified
        live). Typing the full "first last" string (with a space) also
        never surfaced a suggestion in testing; querying by first name alone
        does -- the suggestion service appears to prefix-match a single
        name token, not a multi-word query. fill_autocomplete() waits for
        and selects the suggestion matching the full name (filtering out
        the dropdown's transient "Searching...." placeholder) before
        submitting the search."""
        fill_autocomplete(self.page, "Employee Name", first_name, full_name)
        self.search_button.click()
        self.page.wait_for_load_state("networkidle")

    def row_by_name(self, full_name: str) -> Locator:
        return self.rows.filter(has_text=full_name)

    def is_employee_listed(self, full_name: str) -> bool:
        return self.row_by_name(full_name).count() > 0

    def expect_employee_listed(self, full_name: str) -> None:
        """Auto-retrying version of is_employee_listed(), for the moment
        just after an update -- the list can take a brief moment to reflect
        a just-saved change (verified live: an immediate one-shot count()
        check was flaky here, polling resolves it)."""
        expect(self.row_by_name(full_name).first).to_be_visible()

    def delete_employee(self, full_name: str) -> None:
        row = self.row_by_name(full_name).first
        # The native checkbox is visually replaced by an icon overlay that
        # intercepts pointer events (verified live) -- click the icon, which
        # is what a real user actually clicks, rather than force-clicking
        # through the interception.
        row.locator(".oxd-checkbox-input-icon").first.click()
        self.page.get_by_role("button", name="Delete Selected").click()
        self.page.get_by_role("button", name="Yes, Delete").click()
        self.page.wait_for_load_state("networkidle")
