import re

from playwright.sync_api import Page, expect

from pages.base_page import BasePage
from pages.components.login_details_section import LoginDetailsSection
from utils.models import EmployeeData

ADD_EMPLOYEE_PATH = "/web/index.php/pim/addEmployee"


class AddEmployeePage(BasePage):
    def __init__(self, page: Page, base_url: str) -> None:
        super().__init__(page, base_url)
        self.login_details = LoginDetailsSection(page)
        self.first_name_input = page.get_by_placeholder("First Name")
        self.middle_name_input = page.get_by_placeholder("Middle Name")
        self.last_name_input = page.get_by_placeholder("Last Name")
        self.save_button = page.get_by_role("button", name="Save")

    def open(self) -> None:
        self.goto(ADD_EMPLOYEE_PATH)
        expect(self.first_name_input).to_be_visible()

    def fill_names(self, data: EmployeeData) -> None:
        self.first_name_input.fill(data.first_name)
        if data.middle_name:
            self.middle_name_input.fill(data.middle_name)
        self.last_name_input.fill(data.last_name)

    def save(self) -> int:
        """Saves and returns the new employee's empNumber, parsed from the
        redirect URL (.../pim/viewPersonalDetails/empNumber/{n}) -- the
        most reliable source, since it's what OrangeHRM itself navigates to
        on success rather than a value we'd otherwise have to scrape.

        Saving WITH login details creates the employee and its user account
        together in one request -- confirmed live to occasionally exceed
        Playwright's default 30s navigation timeout on this shared public
        instance (a plain employee-only save is comfortably faster), so a
        longer explicit timeout is used here rather than raising the
        suite-wide default just for this one heavier operation."""
        self.save_button.click()
        self.page.wait_for_url(re.compile(r".*empNumber/\d+"), timeout=45_000)
        match = re.search(r"empNumber/(\d+)", self.page.url)
        assert match, f"Could not parse empNumber from URL after save: {self.page.url}"
        return int(match.group(1))
