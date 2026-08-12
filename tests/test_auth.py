import pytest
from playwright.sync_api import expect

from config.environments import EnvConfig
from pages.dashboard_page import DashboardPage
from pages.login_page import LoginPage

pytestmark = [pytest.mark.auth]


@pytest.mark.smoke
def test_valid_login_navigates_to_dashboard(page, env: EnvConfig) -> None:
    login_page = LoginPage(page, env.base_url)
    login_page.open()
    login_page.login(env.admin_username, env.admin_password)

    DashboardPage(page, env.base_url).assert_loaded()


@pytest.mark.regression
def test_invalid_credentials_shows_error_message(page, env: EnvConfig) -> None:
    login_page = LoginPage(page, env.base_url)
    login_page.open()
    login_page.login(env.admin_username, "definitely-wrong-password")

    login_page.assert_login_error_visible()


@pytest.mark.regression
def test_logout_redirects_to_login_page(admin_page, env: EnvConfig) -> None:
    dashboard_page = DashboardPage(admin_page, env.base_url)
    dashboard_page.user_dropdown.logout()

    login_page = LoginPage(admin_page, env.base_url)
    expect(login_page.username_input).to_be_visible()
