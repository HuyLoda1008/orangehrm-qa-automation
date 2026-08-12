import logging
from typing import Generator, Tuple

import pytest

from utils.api_client import OrangeHRMApiClient
from utils.data_generator import generate_employee_data
from utils.models import EmployeeData

logger = logging.getLogger(__name__)


@pytest.fixture
def unique_employee_data() -> EmployeeData:
    return generate_employee_data()


@pytest.fixture
def created_employee(
    api_client: OrangeHRMApiClient, unique_employee_data: EmployeeData
) -> Generator[Tuple[int, EmployeeData], None, None]:
    """Creates an employee via the API (fast) for tests where employee
    creation isn't itself under test -- e.g. update/delete/role tests just
    need *an* employee to exist. Cleanup always runs and never raises: a
    failed cleanup must not mask the real test's pass/fail result."""
    emp_number = api_client.create_employee(unique_employee_data)
    yield emp_number, unique_employee_data
    try:
        api_client.delete_employees([emp_number])
    except Exception as exc:
        logger.warning("cleanup failed for emp_number=%s: %s -- may need manual cleanup", emp_number, exc)
