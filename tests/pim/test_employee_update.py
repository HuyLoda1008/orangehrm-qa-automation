import pytest

from config.environments import EnvConfig
from pages.pim.employee_details_page import EmployeeDetailsPage
from pages.pim.employee_list_page import EmployeeListPage
from utils.api_client import OrangeHRMApiClient
from utils.data_generator import generate_employee_data

pytestmark = [pytest.mark.employee, pytest.mark.regression]


def test_update_personal_details_persists_after_save(
    admin_page, env: EnvConfig, api_client: OrangeHRMApiClient, created_employee
) -> None:
    emp_number, original_data = created_employee
    new_last_name = generate_employee_data().last_name

    details_page = EmployeeDetailsPage(admin_page, env.base_url)
    details_page.open(emp_number)
    details_page.personal_details.update_last_name(new_last_name)

    fetched = api_client.get_employee(emp_number)
    assert fetched["lastName"] == new_last_name


def test_updated_employee_name_reflected_in_employee_list(
    admin_page, env: EnvConfig, created_employee
) -> None:
    emp_number, original_data = created_employee
    new_last_name = generate_employee_data().last_name

    details_page = EmployeeDetailsPage(admin_page, env.base_url)
    details_page.open(emp_number)
    details_page.personal_details.update_last_name(new_last_name)

    employee_list_page = EmployeeListPage(admin_page, env.base_url)
    employee_list_page.open()
    employee_list_page.search_by_name(original_data.first_name, original_data.first_name)

    employee_list_page.expect_employee_listed(new_last_name)


def test_update_employee_preserves_unmodified_fields(
    admin_page, env: EnvConfig, api_client: OrangeHRMApiClient, created_employee
) -> None:
    emp_number, original_data = created_employee
    new_last_name = generate_employee_data().last_name

    details_page = EmployeeDetailsPage(admin_page, env.base_url)
    details_page.open(emp_number)
    details_page.personal_details.update_last_name(new_last_name)

    fetched = api_client.get_employee(emp_number)
    # first/middle name were never touched -- only lastName should change.
    assert fetched["firstName"] == original_data.first_name
    assert fetched["middleName"] == original_data.middle_name
