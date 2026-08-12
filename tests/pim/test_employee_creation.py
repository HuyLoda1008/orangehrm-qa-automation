import pytest

from config.environments import EnvConfig
from pages.pim.add_employee_page import AddEmployeePage
from pages.pim.employee_list_page import EmployeeListPage
from utils.api_client import OrangeHRMApiClient
from utils.data_generator import generate_employee_data, generate_password, generate_username
from utils.models import LoginDetails

pytestmark = [pytest.mark.employee]


@pytest.mark.smoke
def test_create_employee_with_minimal_required_fields(
    admin_page, env: EnvConfig, api_client: OrangeHRMApiClient
) -> None:
    data = generate_employee_data()
    add_employee_page = AddEmployeePage(admin_page, env.base_url)
    add_employee_page.open()
    add_employee_page.fill_names(data)

    emp_number = add_employee_page.save()

    try:
        assert api_client.employee_exists(emp_number)
        fetched = api_client.get_employee(emp_number)
        assert fetched["firstName"] == data.first_name
        assert fetched["lastName"] == data.last_name
    finally:
        api_client.delete_employees([emp_number])


@pytest.mark.smoke
def test_created_employee_is_searchable_in_employee_list(
    admin_page, env: EnvConfig, api_client: OrangeHRMApiClient
) -> None:
    data = generate_employee_data()
    add_employee_page = AddEmployeePage(admin_page, env.base_url)
    add_employee_page.open()
    add_employee_page.fill_names(data)
    emp_number = add_employee_page.save()

    try:
        employee_list_page = EmployeeListPage(admin_page, env.base_url)
        employee_list_page.open()
        # first_name alone (already uuid-suffixed, so unique) is used as
        # both the typed query and the match target -- the full "first
        # middle last" display string has inconsistent spacing (a blank
        # middle name renders as a double space) and isn't worth matching
        # exactly when the unique first name alone is sufficient.
        employee_list_page.search_by_name(data.first_name, data.first_name)

        employee_list_page.expect_employee_listed(data.first_name)
    finally:
        api_client.delete_employees([emp_number])


def test_create_employee_with_login_details_toggle_enabled(
    admin_page, env: EnvConfig, api_client: OrangeHRMApiClient
) -> None:
    data = generate_employee_data()
    login_details = LoginDetails(username=generate_username(), password=generate_password())

    add_employee_page = AddEmployeePage(admin_page, env.base_url)
    add_employee_page.open()
    add_employee_page.fill_names(data)
    add_employee_page.login_details.enable()
    add_employee_page.login_details.fill(login_details)

    emp_number = add_employee_page.save()

    try:
        assert api_client.employee_exists(emp_number)
    finally:
        api_client.delete_employees([emp_number])
