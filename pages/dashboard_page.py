from playwright.sync_api import Page, expect

from pages.base_page import BasePage
from pages.components.nav_menu import NavMenu
from pages.components.user_dropdown import UserDropdown

DASHBOARD_PATH = "/web/index.php/dashboard/index"


class DashboardPage(BasePage):
    def __init__(self, page: Page, base_url: str) -> None:
        super().__init__(page, base_url)
        self.nav_menu = NavMenu(page)
        self.user_dropdown = UserDropdown(page)
        self.heading = page.get_by_role("heading", name="Dashboard")

    def assert_loaded(self) -> None:
        expect(self.heading).to_be_visible()
