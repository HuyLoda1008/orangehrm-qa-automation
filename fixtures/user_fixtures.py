import logging
from typing import Generator, Tuple

import pytest
from playwright.sync_api import Page

from config.environments import EnvConfig
from pages.admin.add_user_page import AddUserPage
from pages.admin.user_list_page import UserListPage
from utils.data_generator import generate_password, generate_username
from utils.models import EmployeeData, UserData

logger = logging.getLogger(__name__)


@pytest.fixture
def created_ess_user(
    admin_page: Page, env: EnvConfig, created_employee: Tuple[int, EmployeeData]
) -> Generator[UserData, None, None]:
    """User creation has no confirmed-working internal API route (only
    employee CRUD does -- see utils/api_client.py), so this fixture
    legitimately drives the UI. Linked to the employee from
    `created_employee`, which owns its own API-based cleanup."""
    _, employee_data = created_employee
    full_name = f"{employee_data.first_name} {employee_data.last_name}"
    user = UserData(
        role="ESS",
        employee_name=full_name,
        username=generate_username(),
        password=generate_password(),
    )

    add_user_page = AddUserPage(admin_page, env.base_url)
    add_user_page.open()
    add_user_page.fill(user)
    add_user_page.save()

    yield user

    try:
        user_list_page = UserListPage(admin_page, env.base_url)
        user_list_page.open()
        user_list_page.search_by_username(user.username)
        if user_list_page.is_user_listed(user.username):
            user_list_page.delete_user(user.username)
    except Exception as exc:
        logger.warning("cleanup failed for user=%s: %s -- may need manual cleanup", user.username, exc)
