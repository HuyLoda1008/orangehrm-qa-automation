from playwright.sync_api import Page


class NavMenu:
    """Site-wide left sidebar, present on every authenticated page. Composed
    into a page object via `self.nav_menu = NavMenu(page)` instead of being
    redefined per page."""

    def __init__(self, page: Page) -> None:
        self.page = page

    def navigate_to(self, section: str) -> None:
        self.page.get_by_role("link", name=section, exact=True).click()

    def is_admin_menu_visible(self) -> bool:
        """Returns a bool (not an assertion) so both the positive Admin case
        and the negative ESS case can share this one method."""
        return self.page.get_by_role("link", name="Admin", exact=True).count() > 0
