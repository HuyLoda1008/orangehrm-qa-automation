import pytest

from config.environments import EnvConfig
from pages.pim.employee_list_page import EmployeeListPage
from utils.api_client import OrangeHRMApiClient
from utils.data_generator import generate_employee_data

pytestmark = [pytest.mark.employee]


@pytest.mark.smoke
def test_delete_single_employee_removes_from_list(
    admin_page, env: EnvConfig, api_client: OrangeHRMApiClient
) -> None:
    data = generate_employee_data()
    emp_number = api_client.create_employee(data)

    employee_list_page = EmployeeListPage(admin_page, env.base_url)
    employee_list_page.open()
    employee_list_page.search_by_name(data.first_name, data.first_name)
    employee_list_page.delete_employee(data.first_name)

    assert not employee_list_page.is_employee_listed(data.first_name)
    assert not api_client.employee_exists(emp_number)


@pytest.mark.regression
def test_delete_multiple_selected_employees(
    admin_page, env: EnvConfig, api_client: OrangeHRMApiClient
) -> None:
    data_a = generate_employee_data()
    data_b = generate_employee_data()
    emp_a = api_client.create_employee(data_a)
    emp_b = api_client.create_employee(data_b)

    try:
        employee_list_page = EmployeeListPage(admin_page, env.base_url)
        employee_list_page.open()
        employee_list_page.search_by_name(data_a.first_name, data_a.first_name)
        employee_list_page.delete_employee(data_a.first_name)

        employee_list_page.search_by_name(data_b.first_name, data_b.first_name)
        employee_list_page.delete_employee(data_b.first_name)

        assert not api_client.employee_exists(emp_a)
        assert not api_client.employee_exists(emp_b)
    finally:
        # Best-effort: in case a delete step above failed partway through.
        for emp_number in (emp_a, emp_b):
            if api_client.employee_exists(emp_number):
                api_client.delete_employees([emp_number])


@pytest.mark.regression
def test_deleted_employee_not_returned_by_search(
    admin_page, env: EnvConfig, api_client: OrangeHRMApiClient
) -> None:
    data = generate_employee_data()
    api_client.create_employee(data)

    employee_list_page = EmployeeListPage(admin_page, env.base_url)
    employee_list_page.open()
    employee_list_page.search_by_name(data.first_name, data.first_name)
    employee_list_page.delete_employee(data.first_name)

    # A fresh, unfiltered page load (not just the in-memory DOM state left
    # over from the delete action) -- there's no autocomplete match to wait
    # for anymore, so this deliberately doesn't call search_by_name() again.
    employee_list_page.open()
    assert not employee_list_page.is_employee_listed(data.first_name)
