from playwright.sync_api import Page, expect

from pages.base_page import BasePage

LOGIN_PATH = "/web/index.php/auth/login"


class LoginPage(BasePage):
    def __init__(self, page: Page, base_url: str) -> None:
        super().__init__(page, base_url)
        self.username_input = page.get_by_placeholder("Username")
        self.password_input = page.get_by_placeholder("Password")
        self.login_button = page.get_by_role("button", name="Login")
        self.error_alert = page.locator(".oxd-alert-content--error")

    def open(self) -> None:
        self.goto(LOGIN_PATH)
        expect(self.username_input).to_be_visible()

    def login(self, username: str, password: str) -> None:
        self.username_input.fill(username)
        self.password_input.fill(password)
        self.login_button.click()

    def assert_login_error_visible(self) -> None:
        expect(self.error_alert).to_be_visible()
