from typing import Any, Dict

from utils.models import EmployeeData


def assert_employee_matches(expected: EmployeeData, actual: Dict[str, Any]) -> None:
    mismatches = []
    if actual.get("firstName") != expected.first_name:
        mismatches.append(f"firstName: expected {expected.first_name!r}, got {actual.get('firstName')!r}")
    if actual.get("lastName") != expected.last_name:
        mismatches.append(f"lastName: expected {expected.last_name!r}, got {actual.get('lastName')!r}")
    if actual.get("middleName") != expected.middle_name:
        mismatches.append(f"middleName: expected {expected.middle_name!r}, got {actual.get('middleName')!r}")
    assert not mismatches, "Employee field mismatch:\n" + "\n".join(mismatches)
