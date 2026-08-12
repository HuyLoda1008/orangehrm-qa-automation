import pytest

from config.environments import EnvConfig
from pages.dashboard_page import DashboardPage
from pages.login_page import LoginPage

pytestmark = [pytest.mark.role_based, pytest.mark.regression]


def test_admin_user_sees_full_admin_menu(admin_page, env: EnvConfig) -> None:
    dashboard_page = DashboardPage(admin_page, env.base_url)
    assert dashboard_page.nav_menu.is_admin_menu_visible()


def test_ess_user_does_not_see_admin_menu(browser, env: EnvConfig, created_ess_user) -> None:
    # A fresh, isolated context -- NOT admin_page's context/cookies -- so
    # this is a genuine ESS-only session, not Admin's session with a
    # filtered view.
    context = browser.new_context()
    page = context.new_page()
    try:
        login_page = LoginPage(page, env.base_url)
        login_page.open()
        login_page.login(created_ess_user.username, created_ess_user.password)

        dashboard_page = DashboardPage(page, env.base_url)
        dashboard_page.assert_loaded()
        assert not dashboard_page.nav_menu.is_admin_menu_visible()
    finally:
        context.close()


def test_ess_user_direct_navigation_to_admin_url_is_blocked(
    browser, env: EnvConfig, created_ess_user
) -> None:
    """Defense-in-depth: menu hiding alone isn't access control -- an ESS
    user who directly types the Admin URL must still be blocked, not just
    kept from seeing the link."""
    context = browser.new_context()
    page = context.new_page()
    try:
        login_page = LoginPage(page, env.base_url)
        login_page.open()
        login_page.login(created_ess_user.username, created_ess_user.password)
        DashboardPage(page, env.base_url).assert_loaded()

        # Verified live: OrangeHRM does NOT redirect away for a blocked
        # route -- the URL stays on /admin/viewSystemUsers, but the content
        # area renders "Credential Required" instead of the user table.
        # URL alone would be a false-negative check here.
        page.goto(f"{env.base_url}/web/index.php/admin/viewSystemUsers")
        page.wait_for_load_state("networkidle")

        assert page.get_by_text("Credential Required").is_visible()
    finally:
        context.close()
