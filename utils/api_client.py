"""
Wrapper around OrangeHRM's internal `/web/index.php/api/v2/pim/employees`
endpoints -- the same routes the product's own Vue SPA calls, session-cookie
authenticated (no separate token). Confirmed live against the demo instance:

- POST   .../employees            -> create, 200, returns {"data": {"empNumber": ...}}
- GET    .../employees/{id}       -> fetch one, 200
- DELETE .../employees (JSON body {"ids": [...]}) -> 200. A query-param form
  (`ids[]=`) returns 404 -- this endpoint only accepts a JSON body.
- PUT .../employees/{id} (bare) -> confirmed 403 Unauthorized even with an
  `X-Requested-With` header added -- NOT the real update route despite
  matching the create/get/delete URL pattern.
- PUT .../employees/{id}/personal-details -> the ACTUAL update route (found
  by capturing the request the product's own Save button sends -- not
  guessable from the URL pattern alone). Requires the full personal-details
  payload shape (firstName/lastName/middleName plus several optional
  fields the UI always sends, e.g. otherId/drivingLicenseNo/gender/
  birthday/smoker/militaryService) -- update_employee() below sends the
  same shape, defaulting the fields this project doesn't model.

This is intentionally undocumented/unofficial (not OrangeHRM's public,
supported REST API product) -- used here to satisfy the assignment's
explicit "API-level verification" requirement, with UI assertions as the
reliable fallback everywhere else.
"""

from typing import Any, Dict, List

from playwright.sync_api import APIRequestContext

from utils.models import EmployeeData

EMPLOYEES_PATH = "/web/index.php/api/v2/pim/employees"
_HEADERS = {"X-Requested-With": "XMLHttpRequest"}


class OrangeHRMApiClient:
    def __init__(self, request: APIRequestContext, base_url: str) -> None:
        self._request = request
        self._base_url = base_url

    def create_employee(self, data: EmployeeData) -> int:
        response = self._request.post(
            f"{self._base_url}{EMPLOYEES_PATH}",
            data={
                "firstName": data.first_name,
                "middleName": data.middle_name,
                "lastName": data.last_name,
            },
            headers=_HEADERS,
        )
        assert response.status == 200, f"create_employee failed: {response.status} {response.text()}"
        return int(response.json()["data"]["empNumber"])

    def get_employee(self, emp_number: int) -> Dict[str, Any]:
        response = self._request.get(f"{self._base_url}{EMPLOYEES_PATH}/{emp_number}")
        assert response.status == 200, f"get_employee failed: {response.status} {response.text()}"
        result: Dict[str, Any] = response.json()["data"]
        return result

    def update_employee(self, emp_number: int, data: EmployeeData) -> Dict[str, Any]:
        response = self._request.put(
            f"{self._base_url}{EMPLOYEES_PATH}/{emp_number}/personal-details",
            data={
                "firstName": data.first_name,
                "middleName": data.middle_name,
                "lastName": data.last_name,
                "employeeId": data.employee_id,
                "otherId": "",
                "drivingLicenseNo": "",
                "drivingLicenseExpiredDate": None,
                "gender": None,
                "birthday": None,
                "ssnNumber": "",
                "sinNumber": "",
                "nickname": "",
                "smoker": False,
                "militaryService": "",
            },
            headers=_HEADERS,
        )
        assert response.status == 200, f"update_employee failed: {response.status} {response.text()}"
        result: Dict[str, Any] = response.json()["data"]
        return result

    def employee_exists(self, emp_number: int) -> bool:
        response = self._request.get(f"{self._base_url}{EMPLOYEES_PATH}/{emp_number}")
        if response.status != 200:
            return False
        return response.json().get("data") is not None

    def delete_employees(self, emp_numbers: List[int]) -> None:
        response = self._request.delete(
            f"{self._base_url}{EMPLOYEES_PATH}",
            data={"ids": [str(n) for n in emp_numbers]},
            headers=_HEADERS,
        )
        assert response.status == 200, f"delete_employees failed: {response.status} {response.text()}"
