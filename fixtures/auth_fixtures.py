import pytest
from playwright.sync_api import APIRequestContext, Page

from config.environments import EnvConfig, get_env_config
from pages.dashboard_page import DashboardPage
from pages.login_page import LoginPage
from utils.api_client import OrangeHRMApiClient


@pytest.fixture(scope="session")
def env() -> EnvConfig:
    return get_env_config()


@pytest.fixture
def admin_page(page: Page, env: EnvConfig) -> Page:
    """Logs in as Admin via the UI once per test and returns the same
    `page`, already past login. UI login (not storageState reuse) is fast
    enough for a suite this size -- a deliberate simplicity choice, not an
    oversight; see README "Key design decisions"."""
    login_page = LoginPage(page, env.base_url)
    login_page.open()
    login_page.login(env.admin_username, env.admin_password)
    DashboardPage(page, env.base_url).assert_loaded()
    return page


@pytest.fixture
def admin_api_context(admin_page: Page) -> APIRequestContext:
    """The already-logged-in browser context's request API -- reuses the
    same session cookie automatically, no separate auth needed."""
    return admin_page.context.request


@pytest.fixture
def api_client(admin_api_context: APIRequestContext, env: EnvConfig) -> OrangeHRMApiClient:
    return OrangeHRMApiClient(admin_api_context, env.base_url)
