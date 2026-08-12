import pytest

from config.environments import EnvConfig
from pages.pim.add_employee_page import AddEmployeePage
from utils.api_client import OrangeHRMApiClient
from utils.assertions import assert_employee_matches
from utils.data_generator import generate_employee_data

pytestmark = [pytest.mark.employee, pytest.mark.api, pytest.mark.regression]


def test_ui_created_employee_persisted_fields_match_api(
    admin_page, env: EnvConfig, api_client: OrangeHRMApiClient
) -> None:
    """The PDF's "API-level verification" item: an employee created through
    the UI form is verified by reading it back through the API, not by
    re-reading the same UI form that wrote it -- confirms persistence on
    the server side, not just optimistic client-side state."""
    data = generate_employee_data()
    add_employee_page = AddEmployeePage(admin_page, env.base_url)
    add_employee_page.open()
    add_employee_page.fill_names(data)
    emp_number = add_employee_page.save()

    try:
        fetched = api_client.get_employee(emp_number)
        assert_employee_matches(data, fetched)
    finally:
        api_client.delete_employees([emp_number])


def test_api_created_employee_matches_what_was_sent(api_client: OrangeHRMApiClient) -> None:
    data = generate_employee_data()
    emp_number = api_client.create_employee(data)

    try:
        fetched = api_client.get_employee(emp_number)
        assert_employee_matches(data, fetched)
        assert fetched["empNumber"] == emp_number
    finally:
        api_client.delete_employees([emp_number])


def test_api_updated_employee_reflects_new_values(api_client: OrangeHRMApiClient) -> None:
    data = generate_employee_data()
    emp_number = api_client.create_employee(data)
    updated = generate_employee_data()

    try:
        api_client.update_employee(emp_number, updated)

        fetched = api_client.get_employee(emp_number)
        assert_employee_matches(updated, fetched)
    finally:
        api_client.delete_employees([emp_number])


def test_api_get_employee_returns_error_after_deletion(api_client: OrangeHRMApiClient) -> None:
    data = generate_employee_data()
    emp_number = api_client.create_employee(data)
    assert api_client.employee_exists(emp_number)

    api_client.delete_employees([emp_number])

    assert not api_client.employee_exists(emp_number)
