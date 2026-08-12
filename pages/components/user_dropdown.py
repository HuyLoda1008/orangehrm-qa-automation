from playwright.sync_api import Page


class UserDropdown:
    """Top-right avatar menu -- distinct from the left NavMenu (Admin/PIM/...)."""

    def __init__(self, page: Page) -> None:
        self.page = page
        self._trigger = page.locator(".oxd-userdropdown-tab")

    def logout(self) -> None:
        self._trigger.click()
        self.page.get_by_role("menuitem", name="Logout").click()
