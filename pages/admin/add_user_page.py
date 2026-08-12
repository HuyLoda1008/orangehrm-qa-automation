from playwright.sync_api import Page, expect

from pages.base_page import BasePage
from pages.oxd_locators import fill_autocomplete, group_input, select_option
from utils.models import UserData

ADD_USER_PATH = "/web/index.php/admin/saveSystemUser"


class AddUserPage(BasePage):
    def __init__(self, page: Page, base_url: str) -> None:
        super().__init__(page, base_url)
        self.save_button = page.get_by_role("button", name="Save")

    def open(self) -> None:
        self.goto(ADD_USER_PATH)
        expect(self.save_button).to_be_visible()

    def fill(self, user: UserData) -> None:
        select_option(self.page, "User Role", user.role)
        # The autocomplete only reliably matches a single name token, not a
        # multi-word "first [middle] last" query, and the option's own
        # displayed text has inconsistent spacing when middleName is blank
        # (verified live -- same constraints as
        # EmployeeListPage.search_by_name). The first token of
        # employee_name is the uuid-suffixed first name, unique enough to
        # use as both the typed query and the option match target.
        first_token = user.employee_name.split()[0]
        fill_autocomplete(self.page, "Employee Name", first_token, first_token)
        group_input(self.page, "Username").fill(user.username)
        select_option(self.page, "Status", "Enabled" if user.enabled else "Disabled")
        group_input(self.page, "Password").fill(user.password)
        group_input(self.page, "Confirm Password").fill(user.password)

    def save(self) -> None:
        # No navigation happens on save (stays on this URL, shows a
        # "Successfully Saved" toast) -- wait_for_load_state("networkidle")
        # is unreliable here for the same reason as PersonalDetailsTab's
        # save (an AJAX save, not a navigation). Wait for the actual
        # POST .../api/v2/admin/users response instead.
        with self.page.expect_response(
            lambda r: r.url.endswith("/api/v2/admin/users") and r.request.method == "POST"
        ):
            self.save_button.click()
