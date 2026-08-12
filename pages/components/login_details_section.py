from playwright.sync_api import Page

from pages.oxd_locators import group_input, group_radio
from utils.models import LoginDetails


class LoginDetailsSection:
    """The 'Create Login Details' toggle lives on the SAME form/URL as Add
    Employee -- not a separate page. Modeled as a composed sub-component
    (same pattern as NavMenu) rather than a second PageObject, so
    AddEmployeePage stays focused on employee fields and this stays focused
    on credential fields: `add_employee_page.login_details.enable(); ...fill(...)`.
    """

    def __init__(self, page: Page) -> None:
        self.page = page
        self._toggle = page.locator(".oxd-switch-input").first

    def enable(self) -> None:
        self._toggle.click()

    def fill(self, details: LoginDetails) -> None:
        group_input(self.page, "Username").fill(details.username)
        status_label = "Enabled" if details.enabled else "Disabled"
        group_radio(self.page, status_label).check()
        group_input(self.page, "Password").fill(details.password)
        group_input(self.page, "Confirm Password").fill(details.password)
