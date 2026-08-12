"""
Unique test-data generation.

OrangeHRM's demo instance is a single, shared, publicly-writable environment
that is NOT reset between test runs -- every value this project writes must
be provably unique so repeated CI runs (and other people's manual testing)
never collide. `uuid4().hex[:8]` is used rather than a timestamp because a
timestamp alone collides across parallel workers started in the same second.
"""

import uuid

from utils.models import EmployeeData


def _unique_tag() -> str:
    return uuid.uuid4().hex[:8]


def generate_employee_data() -> EmployeeData:
    # Verified live: this shared demo instance carries years of other
    # testers' data, much of it generically prefixed "QA"/"Test"/"Automation".
    # The Employee Name autocomplete only surfaces a limited number of
    # matches -- a generic first name can get buried and never appear in
    # the suggestion list at all (observed: a plain "QA ..." employee never
    # surfaced within 30s). Both name parts get the unique tag so this
    # run's employee has a genuinely distinctive prefix.
    tag = _unique_tag()
    return EmployeeData(first_name=f"Qaz{tag}", last_name=f"Automation{tag}", middle_name="Test")


def generate_username(prefix: str = "qaess") -> str:
    return f"{prefix}{_unique_tag()}"


def generate_password() -> str:
    # Meets OrangeHRM's complexity rule: upper + lower + digit + special, len >= 7.
    return f"Qa!{_unique_tag()}"
