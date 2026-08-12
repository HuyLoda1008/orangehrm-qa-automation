from dataclasses import dataclass
from typing import Optional


@dataclass
class EmployeeData:
    first_name: str
    last_name: str
    middle_name: str = ""
    employee_id: Optional[str] = None


@dataclass
class LoginDetails:
    username: str
    password: str
    enabled: bool = True


@dataclass
class UserData:
    role: str  # "Admin" | "ESS" | "Supervisor"
    employee_name: str
    username: str
    password: str
    enabled: bool = True
