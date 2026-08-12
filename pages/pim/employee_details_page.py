from playwright.sync_api import Page

from pages.base_page import BasePage
from pages.pim.personal_details_tab import PersonalDetailsTab

PERSONAL_DETAILS_PATH = "/web/index.php/pim/viewPersonalDetails/empNumber/%s"


class EmployeeDetailsPage(BasePage):
    """Tab container. OrangeHRM lands on the Personal Details tab by default
    when navigating directly to an employee -- only that tab is in this
    project's scope (see Part 1), so it's exposed directly rather than
    requiring an extra open_personal_details_tab() navigation step."""

    def __init__(self, page: Page, base_url: str) -> None:
        super().__init__(page, base_url)
        self.personal_details = PersonalDetailsTab(page)

    def open(self, emp_number: int) -> None:
        # Waiting only for the name inputs to be *visible* was unreliable
        # (verified live): this is a Vue SPA that renders the input shells
        # first, then fetches GET .../personal-details and populates them
        # slightly later -- a fill() issued in that window gets silently
        # clobbered when hydration completes. Waiting for that GET to
        # finish first guarantees hydration has already happened.
        expected_url = f"/pim/employees/{emp_number}/personal-details"
        with self.page.expect_response(lambda r: r.url.endswith(expected_url) and r.request.method == "GET"):
            self.goto(PERSONAL_DETAILS_PATH % emp_number)
        self.personal_details.assert_loaded()
