# OrangeHRM QA Automation

Senior QA Automation Engineer technical test. E2E automation (Playwright +
pytest) covering the full employee lifecycle on the [OrangeHRM public
demo](https://opensource-demo.orangehrmlive.com/web/index.php/auth/login),
plus a K6 performance-testing bonus section.

## 1. Overview

| Assignment item | Where |
|---|---|
| Authentication | `tests/test_auth.py` |
| Employee creation | `tests/pim/test_employee_creation.py` |
| Role-based validation | `tests/admin/test_role_based_access.py` (+ `test_user_management.py`) |
| Employee update | `tests/pim/test_employee_update.py` |
| API-level verification | `tests/pim/test_employee_api_verification.py` |
| Employee deletion | `tests/pim/test_employee_deletion.py` |

22 tests, all passing live and in CI.

## 2. Architecture

```
config/environments.py    EnvConfig dataclass + registry, TEST_ENV-selected
pages/
  base_page.py             thin: __init__(page, base_url), goto(path)
  oxd_locators.py           shared locator helpers for OrangeHRM's "oxd" UI library
  login_page.py, dashboard_page.py
  components/               NavMenu, UserDropdown, LoginDetailsSection (composed pieces)
  pim/                       EmployeeListPage, AddEmployeePage, EmployeeDetailsPage, PersonalDetailsTab
  admin/                     UserListPage, AddUserPage
utils/
  models.py, data_generator.py, assertions.py
  api_client.py             OrangeHRMApiClient -- session-cookie-authenticated internal API
fixtures/                   auth_fixtures, employee_fixtures, user_fixtures (+ cleanup)
tests/                      conftest.py, test_auth.py, pim/, admin/
scripts/check_pom_boundary.py   AST check: no page.click/fill/... inside tests/**
k6/                          login + employee-creation performance tests (bonus)
Dockerfile                  version-matched to the playwright== pin, runs `pytest -m smoke`
.github/workflows/
  ci.yml                     lint -> test (smoke on push/PR, scheduled full regression) + docker build/run
  k6-perf.yml                separate, scheduled/manual only
```

## 3. Key design decisions

- **Thin `BasePage`** (`__init__` + `goto()` only) — trusts Playwright's own
  `expect()` auto-wait instead of a hand-rolled wait-helper library.
- **`AddEmployeePage` composes `LoginDetailsSection`.** "Create Login
  Details" lives on the same form as Add Employee, not a separate page, so
  it's a sub-component, not a second PageObject.
- **`pages/oxd_locators.py`** locates fields by walking up from an
  exact-text label to its closest `.oxd-input-group` ancestor (XPath
  `ancestor::`, like DOM's `closest()`) — OrangeHRM's labels aren't
  `for`-bound, and radio pairs sit in *nested* groups, so simpler
  approaches (substring-match a group, or "one level up") both resolve
  ambiguously. Also handles the autocomplete's transient
  `"Searching...."` placeholder so a click can't land on it.
- **Hybrid API + UI.** The internal API creates/deletes test data fast for
  fixtures; UI drives whatever's actually under test, and API responses
  verify persistence (the assignment's "API-level verification" item).
- **Internal API gotchas**, found only via live network capture (see
  `utils/api_client.py` docstring): the real update route is
  `PUT .../{id}/personal-details`, not `PUT .../{id}`; `DELETE` needs a
  JSON body (`{"ids": [...]}`), not query params; every mutating request
  needs `X-Requested-With: XMLHttpRequest`; the update route's accepted
  payload shape changed between two runs against the same instance with no
  code change here (see §11).
- **`TEST_ENV`-keyed config registry** even though only one real
  environment (the public demo) exists — proves config isn't hardcoded
  without pretending a staging env exists.
- **No per-worker identity/cookie scheme.** That complexity matters for a
  multi-tenant product; OrangeHRM's demo is a single shared instance, so
  each test just gets a fresh browser context and unique data instead.
- **Login via UI, not storageState reuse** — simpler, and login is a small
  fraction of this suite's ~5 min runtime.

## 4. Setup

```bash
make setup
# or: python3 -m venv .venv && source .venv/bin/activate
#     pip install -r requirements.txt -r requirements-dev.txt
#     playwright install --with-deps chromium
cp .env.example .env   # defaults already point at the public demo
```

Or via Docker, no local Python/Playwright install needed:

```bash
docker build -t orangehrm-qa-automation .
docker run --rm orangehrm-qa-automation                 # smoke suite (the image's default CMD)
docker run --rm orangehrm-qa-automation pytest -m regression --browser chromium
```

Python 3.9+. For K6: `brew install k6` or see [k6.io/docs/get-started/installation](https://k6.io/docs/get-started/installation/).

## 5. Execution

```bash
make test              # full suite, headless
make test-smoke        # tagged smoke
make test-regression   # tagged regression
make test-headed       # headed, local debugging
make rerun-failed      # re-run only what failed last run
make lint / typecheck  # ruff + POM-boundary / mypy --strict
```

Marker selection also works directly: `pytest -m "employee and api"`.

## 6. Test data management

OrangeHRM's demo is shared and never reset. `utils/data_generator.py`
suffixes **both** first and last name with `uuid4().hex[:8]` — a generic
first name (plain `"QA"`) was observed to get lost among years of other
testers' data, since the search autocomplete only surfaces a limited
number of matches. `fixtures/employee_fixtures.py:created_employee`
creates via API and always attempts cleanup on teardown, swallowing (not
raising) cleanup failures so they can't mask a real test failure. Honest
caveat: a CI run killed mid-test can leave a row behind
(`Qaz<hex>`/`qaess<hex>`, safe to delete manually) — there's no automated
sweep for this.

## 7. Tagging strategy

| Marker | Meaning |
|---|---|
| `smoke` | fast, must-pass subset covering the core employee lifecycle |
| `regression` | broader coverage, not required on every push |
| `auth` | login/logout |
| `employee` | PIM employee create/update/delete |
| `user_management` | Admin > User Management |
| `role_based` | role-based access validation (Admin vs ESS) |
| `api` | exercises the internal OrangeHRM API directly |
| `ui` | UI-only assertions, no API involved |

~8 deliberate markers, not dozens — right-sized for a solo 3-day project.
`--strict-markers` makes a typo'd marker fail loudly.

## 8. Reliability & flaky-test strategy

**Two distinct mechanisms:** `pytest-rerunfailures` (`--reruns=1
--reruns-delay=3`) retries immediately within the same run, for transient
blips. Separately, a `pytest_terminal_summary` hook writes
`reports/failed_tests.log` (a ready `-k` expression) after any run with
failures; `make rerun-failed` re-runs exactly that subset later — a
deliberate, reviewed re-run, not an automatic one.

**Smart waiting, not blind sleeps.** No `page.wait_for_timeout()` with an
unexplained magic number anywhere. `expect()` is used throughout;
`page.expect_response(...)` replaces `wait_for_load_state("networkidle")`
wherever that heuristic was tested and found unreliable for this app's
AJAX saves.

**Two real bugs this caught, live:**
1. `EmployeeDetailsPage.open()` waited only for inputs to be *visible*
   before filling — but the SPA populates them from a `GET
   .../personal-details` slightly *after* they render, silently
   overwriting a `fill()` issued in that window. Fixed by waiting for that
   GET to finish first.
2. `test_delete_single_employee_removes_from_list` checked
   `employee_exists()` once right after a UI delete — under CI's parallel
   `-n auto` load, the API read path occasionally lagged behind the delete
   by a moment, recurring even through one rerun. Fixed with
   `OrangeHRMApiClient.wait_until_deleted()`, which polls instead of
   checking once.

**Failure artifacts:** `--screenshot=only-on-failure
--video=retain-on-failure --tracing=retain-on-failure` (pytest-playwright
built-ins, no custom capture code).

**Detection in practice:** a test that fails once and passes on the
immediate rerun is *suspect*-flaky; the real signal is repeated appearance
in `failed_tests.log` across independent CI runs. Failing the same way
every time regardless of retries means a real regression, not flakiness.

## 9. CI/CD

`ci.yml`: `lint` (ruff, ruff format, POM-boundary, mypy) gates `test`
(`pytest -n auto`; `smoke` on push/PR, `smoke or regression` on manual
dispatch or the daily 03:00 UTC schedule). Artifacts (HTML report,
screenshots/videos/traces, `failed_tests.log`) upload on `if: always()`.
Full regression runs on a schedule, not every push, out of consideration
for the shared public instance.

A `docker` job builds the image on every push/PR; it also runs the smoke
suite inside that image, but only on manual `workflow_dispatch` — avoids
doubling live-demo load on every push.

`k6-perf.yml` is decoupled — manual dispatch + weekly schedule only, never
on push, since perf tests write load to that same shared instance.

## 10. K6 performance tests (bonus)

`k6/lib/auth.js` extracts OrangeHRM's CSRF token from the login page's raw
HTML (embedded as a Vue prop, `:token="&quot;...&quot;"` — not a plain
input, found via live capture) and POSTs it with credentials to
`/web/index.php/auth/validate`; success is a `302` to `/dashboard/index`.
k6's per-VU cookie jar carries the session to later requests automatically.

- `k6/login_test.js` — 5 VUs, 30s. Thresholds: `p(95)<2000ms`,
  `http_req_failed rate<0.01`.
- `k6/create_employee_test.js` — login + `POST .../pim/employees` with a
  unique name, then best-effort delete. 3 VUs, 30s. Thresholds:
  `p(95)<2500ms`, `rate<0.02`.

Deliberately light load — a shared public instance, not a dedicated perf
environment. `make k6-login` / `make k6-create-employee`; reports land in
`reports/k6/` (HTML dashboard + JSON summary), uploaded as CI artifacts.

## 11. Known limitations / scope decisions

- Internal API endpoints are undocumented/unofficial and can change
  without notice — already observed once (§3, §8.1). UI assertions are
  the reliable fallback; the API exists to satisfy "API-level verification."
- Chromium only — a scope choice, not a limitation (`--browser
  firefox/webkit` works identically via pytest-playwright).
- No per-worker isolation, no multi-environment config beyond the one real
  environment — not needed at this scale (§3).
- `pytest -n auto` in CI adds concurrent load on the shared demo; if that
  measurably increases flakiness over time, the fix is tuning `-n` down,
  not more retries.

## 12. Reviewer notes

- `utils/api_client.py` and `pages/oxd_locators.py` docstrings document
  the gotchas found via live investigation (wrong routes, ambiguous
  locators, a shifting payload schema) in more detail than this README.
- §8's flaky-test writeup is drawn from two bugs actually hit and fixed
  during this build, not written from general principles alone.
