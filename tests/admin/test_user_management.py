import pytest

from config.environments import EnvConfig
from pages.admin.add_user_page import AddUserPage
from pages.admin.user_list_page import UserListPage
from utils.data_generator import generate_password, generate_username
from utils.models import UserData

pytestmark = [pytest.mark.user_management, pytest.mark.regression]


def test_admin_creates_user_linked_to_existing_employee(admin_page, env: EnvConfig, created_employee) -> None:
    _, employee_data = created_employee
    full_name = f"{employee_data.first_name} {employee_data.last_name}"
    user = UserData(
        role="ESS", employee_name=full_name, username=generate_username(), password=generate_password()
    )

    add_user_page = AddUserPage(admin_page, env.base_url)
    add_user_page.open()
    add_user_page.fill(user)
    add_user_page.save()

    user_list_page = UserListPage(admin_page, env.base_url)
    user_list_page.open()
    user_list_page.search_by_username(user.username)

    try:
        assert user_list_page.is_user_listed(user.username)
    finally:
        user_list_page.delete_user(user.username)


def test_created_user_appears_in_user_list(admin_page, env: EnvConfig, created_ess_user) -> None:
    user_list_page = UserListPage(admin_page, env.base_url)
    user_list_page.open()
    user_list_page.search_by_username(created_ess_user.username)

    assert user_list_page.is_user_listed(created_ess_user.username)


def test_delete_user_removes_from_list(admin_page, env: EnvConfig, created_employee) -> None:
    _, employee_data = created_employee
    full_name = f"{employee_data.first_name} {employee_data.last_name}"
    user = UserData(
        role="ESS", employee_name=full_name, username=generate_username(), password=generate_password()
    )

    add_user_page = AddUserPage(admin_page, env.base_url)
    add_user_page.open()
    add_user_page.fill(user)
    add_user_page.save()

    user_list_page = UserListPage(admin_page, env.base_url)
    user_list_page.open()
    user_list_page.search_by_username(user.username)
    user_list_page.delete_user(user.username)

    user_list_page.open()
    assert not user_list_page.is_user_listed(user.username)
