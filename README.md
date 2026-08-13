# OrangeHRM QA Automation

Senior QA Automation Engineer technical test. E2E automation (Playwright +
pytest) covering the full employee lifecycle on the [OrangeHRM public
demo](https://opensource-demo.orangehrmlive.com/web/index.php/auth/login),
plus a K6 performance-testing bonus section.

Architecture draws on two influences: patterns worth borrowing from a
larger enterprise Playwright+pytest suite — hybrid API+UI testing,
fixture-based cleanup, a small deliberate tag taxonomy — and
**demoblaze-automation-python** (a smaller, modern single-site sibling
project) for scale-appropriate discipline: a thin `BasePage`,
role/label-first locators, a POM-boundary AST check, and a portable
failed-tests rerun log. Neither is copied wholesale; see "Key design
decisions" below for what was deliberately borrowed vs. deliberately left
out.

## 1. Overview

Scope (maps to the assignment's Part 1):

| Item | Where |
|---|---|
| Authentication | `tests/test_auth.py` |
| Employee creation | `tests/pim/test_employee_creation.py` |
| Role-based validation | `tests/admin/test_role_based_access.py` (+ `test_user_management.py`, which the role test depends on) |
| Employee update | `tests/pim/test_employee_update.py` |
| API-level verification | `tests/pim/test_employee_api_verification.py` |
| Employee deletion | `tests/pim/test_employee_deletion.py` |

22 tests total, all passing against the live demo instance at time of
writing.

## 2. Architecture at a glance

```
config/environments.py    EnvConfig dataclass + registry, TEST_ENV-selected
pages/
  base_page.py             thin: __init__(page, base_url), goto(path)
  oxd_locators.py           shared helpers for OrangeHRM's "oxd" component library
  login_page.py, dashboard_page.py
  components/               NavMenu, UserDropdown, LoginDetailsSection -- reusable
                             cross-page pieces, composed into page objects
  pim/                       EmployeeListPage, AddEmployeePage, EmployeeDetailsPage,
                             PersonalDetailsTab
  admin/                     UserListPage, AddUserPage
utils/
  models.py                 EmployeeData / LoginDetails / UserData dataclasses
  data_generator.py         unique test data (shared, non-reset instance -- see below)
  api_client.py             OrangeHRMApiClient -- session-cookie-authenticated internal API
  assertions.py             field-by-field comparison with a readable diff
fixtures/
  auth_fixtures.py          env, admin_page, admin_api_context, api_client
  employee_fixtures.py      unique_employee_data, created_employee (+ cleanup)
  user_fixtures.py          created_ess_user (+ cleanup)
tests/
  conftest.py                plugin registration, expect() timeout, failed_tests.log hook
  test_auth.py
  pim/                       creation, update, deletion, api_verification
  admin/                     user_management, role_based_access
scripts/check_pom_boundary.py   AST check: no page.click/fill/... inside tests/**
k6/                          login + employee-creation performance tests (bonus)
.github/workflows/
  ci.yml                     lint -> test (smoke on push/PR, scheduled full regression)
  k6-perf.yml                separate, scheduled/manual only
```

## 3. Key design decisions

**Thin `BasePage`.** Just `__init__(page, base_url)` + `goto(path)`. Trusts
Playwright's own `expect()` auto-wait/retry directly in page methods and
tests instead of a hand-rolled wait-helper library — a large `BasePage`
grab-bag was a deliberate anti-pattern to avoid here.

**`AddEmployeePage` + `LoginDetailsSection` composition.** The "Create
Login Details" toggle lives on the same form/URL as Add Employee — it
isn't a separate page. `LoginDetailsSection` is a composed sub-component
(same pattern as `NavMenu`), so `AddEmployeePage` stays focused on
employee fields: `add_employee_page.login_details.enable(); ...fill(...)`.

**`pages/oxd_locators.py`.** OrangeHRM's UI component library ("oxd")
renders each field's `<label>` as a descendant of the same
`.oxd-input-group` wrapper as its input — not `for`-bound, so
`get_by_label()` doesn't match. `group_input()`/`group_radio()` locate the
CLOSEST `.oxd-input-group` ancestor of an exact-text label (an XPath
reverse-axis `ancestor::` walk, equivalent to DOM's `closest()`). This
specific framing matters: radio pairs (Enabled/Disabled) sit in *nested*
`.oxd-input-group` elements, so a naive "group containing this text"
filter ambiguously matches both the specific option and its parent group;
a naive "one level up from the label" also fails because the label isn't
the group's direct child. Only "nearest matching ancestor" resolves
correctly — found by hitting both wrong answers live before landing here.

**Hybrid API + UI.** The internal API creates and deletes test data fast
for tests where creation/deletion isn't itself under test (`fixtures/employee_fixtures.py`), while UI is used for what's
actually being tested (the creation/update/deletion flows themselves) and
for the assignment's explicit "API-level verification" requirement.

**Undocumented internal API, used deliberately.** OrangeHRM's Vue SPA
calls `/web/index.php/api/v2/pim/employees[...]` internally; these are not
part of OrangeHRM's official, supported REST API product, but they're
reachable with the same session cookie a UI login already establishes (no
separate token). Several real gotchas found only by capturing live network
traffic, not guessable from the URL alone:
- `PUT .../employees/{id}` (matching the create/get/delete URL pattern) is
  403 Unauthorized. The real update route is
  `PUT .../employees/{id}/personal-details`.
- That route's accepted payload shape isn't stable over time: a larger
  payload (mirroring every field the UI's own request included) was
  accepted at first, then rejected with 422 on a later run against the
  same fields with no code change on this side — the server's accepted
  schema shifted. `utils/api_client.py:update_employee()` now sends a
  minimal, confirmed-working payload instead of chasing the server's
  current shape. Live evidence for "undocumented API, can change without
  notice," not just a hedge in this README.
- `DELETE .../employees` only accepts a JSON body `{"ids": [...]}` — a
  query-param form (`ids[]=`) returns 404.
- Every mutating request needs an `X-Requested-With: XMLHttpRequest`
  header or it's rejected.

**Structured for multiple environments even though only one exists.**
`config/environments.py` is a `TEST_ENV`-keyed registry, not a bare set of
module constants — proving configuration isn't hardcoded — but honestly:
there is currently exactly one real environment (the public demo). This is
a deliberate architectural choice, not a claim that a staging/prod
environment exists for this assignment.

**No per-worker-identity/per-worker-cookie scheme.** A multi-tenant,
multi-agency product testing at enterprise scale typically needs each
parallel worker to carry a fixed, separate user identity and session for
the whole run. OrangeHRM's demo is a *single shared instance*, not
multi-tenant — that whole layer of complexity doesn't apply here and is
intentionally not built. Each test instead gets a fresh Playwright browser
context (via `admin_page`) and its own uniquely-generated data.

**Login via UI, not storageState reuse.** Every test logs in fresh through
the UI (`fixtures/auth_fixtures.py:admin_page`). For a suite this size
(22 tests, ~5 minutes total) the login itself is a small fraction of
runtime — a storageState-caching scheme (worthwhile at much larger scale)
would add real complexity for negligible speedup here. A deliberate
simplicity choice, not an oversight.

## 4. Setup

```bash
make setup
# or manually:
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt -r requirements-dev.txt
playwright install --with-deps chromium

cp .env.example .env   # defaults already point at the public demo
```

Requires Python 3.9+. For the K6 bonus section, also `brew install k6`
(macOS) or see [k6.io/docs/get-started/installation](https://k6.io/docs/get-started/installation/).

## 5. Execution

```bash
make test              # full suite, headless
make test-smoke        # fast subset, tagged smoke
make test-regression   # broader coverage, tagged regression
make test-headed       # full suite, headed (local debugging)
make rerun-failed      # re-run only what failed last run
make lint              # ruff check + POM-boundary enforcement
make typecheck         # mypy --strict (application code)
```

Marker-based selection also works directly: `pytest -m "employee and api"`.
Against a different `TEST_ENV`: `TEST_ENV=demo pytest`.

## 6. Test data management

OrangeHRM's demo is a **shared, publicly-writable instance that is never
reset** — years of other testers' data lives on it permanently. Every
value this project writes must be provably unique, and cleanup must be
reliable:

- `utils/data_generator.py` suffixes every generated name with
  `uuid4().hex[:8]` (not a bare timestamp — must survive parallel workers
  started in the same second) on **both** first and last name. A first
  finding worth calling out: a generic first name like plain `"QA"` was
  observed to get lost in the crowd — the Employee Name autocomplete only
  surfaces a limited number of suggestions, and a common prefix shared
  with years of other testers' data can mean a just-created employee never
  appears in the dropdown within any reasonable timeout. Both name parts
  now carry the unique tag.
- `fixtures/employee_fixtures.py:created_employee` creates via API (fast),
  yields the data, and **always** attempts cleanup on teardown — wrapped in
  `try/except` that only logs a warning on failure, never raises, so a
  failed cleanup can never mask the real test's pass/fail result.
- Honest caveat: if a CI run is killed mid-test (timeout, cancelled job),
  a created employee/user can be left behind. There is no automated sweep
  for this — an occasional leaked row with an obviously-generated name
  (`Qaz<hex>` / `qaess<hex>`) is the known, accepted cost of testing
  against a shared instance without its own sandboxing, and is safe to
  delete manually if noticed.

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

Deliberately ~8 markers, not the dozens a framework can organically grow to
over years — right-sized for a 3-day solo project, not a multi-year
enterprise suite.
`--strict-markers` is on, so a typo'd marker fails loudly instead of
silently matching nothing.

## 8. Reliability & flaky-test strategy

**Two distinct mechanisms — don't conflate them:**
- `pytest-rerunfailures` (`--reruns=1 --reruns-delay=3`, set in
  `pyproject.toml`) retries a failing test **immediately, within the same
  run** — for transient blips (a slow response on the shared demo, a
  brief indexing lag). This is real, not theoretical: several of the
  eventual-consistency issues found below occasionally still surface a
  single time during a full-suite run, and the immediate retry absorbs
  them cleanly.
- A `pytest_terminal_summary` hook in `tests/conftest.py` writes
  `reports/failed_tests.log` — a ready `-k` OR-expression of whatever
  failed — after any run with failures. `make rerun-failed` re-runs
  exactly that subset — a **deliberate, reviewed** re-run of a specific
  failing subset (e.g. after pulling the log out of a CI artifact),
  distinct from the immediate in-run retry above.

**Smart waiting, not blind sleeps.** Zero bare `page.wait_for_timeout()`
calls with an unexplained magic number anywhere in this codebase. Every
wait ties to a real, observed signal:
- `expect(locator).to_be_visible()` / `.to_be_checked()` etc. — Playwright's
  own auto-retrying assertions, used throughout.
- `page.expect_response(lambda r: ...)` — used where a generic
  `wait_for_load_state("networkidle")` was tried first and found
  unreliable for this app's SPA/AJAX saves (verified live, not assumed):
  `PersonalDetailsTab.update_last_name()` and `AddUserPage.save()` neither
  navigate nor necessarily go network-idle in a way Playwright's heuristic
  catches consistently — waiting for the actual save's response
  (`PUT .../personal-details`, `POST .../api/v2/admin/users`) ties the
  wait to the save genuinely completing.
- `fill_autocomplete()` in `oxd_locators.py` explicitly filters out the
  autocomplete dropdown's transient `"Searching...."` placeholder option
  and waits for the *real* matching option to appear, rather than waiting
  for "any option" and risking a click on the placeholder.

**A real bug this surfaced, and the fix, as a case study:** early in
building `EmployeeDetailsPage.open()`, waiting only for the name inputs to
be *visible* before filling a new value was unreliable — the page renders
input shells first, then fetches `GET .../personal-details` and populates
them slightly *after*, so a `fill()` issued in that window got silently
clobbered when hydration completed moments later. The fix waits for that
GET to finish before considering the page loaded, guaranteeing hydration
already happened. This is the concrete difference between "poll for a
generic heuristic" and "wait for the actual condition that matters" —
the same distinction this section opened with, found by hitting it, not
by reasoning about it in the abstract.

**A genuinely recurring one, seen twice in real CI runs (not just
locally):** `test_delete_single_employee_removes_from_list` checked
`api_client.employee_exists()` once, immediately after a UI-driven delete.
Under CI's parallel `-n auto` execution this occasionally still returned
`True` for a moment — the DELETE genuinely succeeded (confirmed via the UI
row disappearing), but the API's read path took a beat to catch up under
concurrent load, and it recurred even after the immediate `--reruns`
retry. This is the API-side version of the exact same eventual-consistency
class as the personal-details case above, so it gets the exact same fix:
`OrangeHRMApiClient.wait_until_deleted()` polls instead of checking once,
rather than leaning harder on retries to paper over a real, repeatable gap.

**Failure artifacts.** `--screenshot=only-on-failure --video=retain-on-failure
--tracing=retain-on-failure` (pytest-playwright's own built-in flags, set
as defaults in `pyproject.toml` — no hand-rolled capture code).

**Detection in practice.** A test that fails once and passes on the
immediate `--reruns` retry is *suspect-flaky*, not confirmed-flaky — the
real signal is repeated appearance in `failed_tests.log` across
independent CI runs (the scheduled daily regression run is what would
surface this pattern over time). A test failing the same way on every run
regardless of retries is a real regression, not flakiness — several of
the bugs documented above were exactly this (deterministic, not flaky)
until root-caused and fixed.

## 9. CI/CD

`.github/workflows/ci.yml`: `lint` job (ruff, ruff format, POM-boundary
check, mypy) gates a `test` job (`pytest -n auto`, smoke marker on
push/PR, `smoke or regression` on manual dispatch or the daily 03:00 UTC
schedule). Artifacts (HTML report, screenshots/videos/traces,
`failed_tests.log`) upload on `if: always()`. The full regression set runs
on a schedule rather than every push — considerate of the shared public
instance, and avoids CI noise from other people's concurrent test data.

`.github/workflows/k6-perf.yml` is **intentionally decoupled** — manual
dispatch + weekly schedule only, never on push. Perf tests generate write
load against a shared public demo; running them on every commit would be
poor citizenship and would pollute the demo with load-test data on every
push.

## 10. K6 performance tests (bonus)

`k6/lib/auth.js` replicates the real login flow: OrangeHRM's login page
embeds a CSRF token as a Vue prop (`:token="&quot;...&quot;"`, HTML-entity
encoded — not a plain `<input name="_token">`, found only by capturing the
raw server-rendered HTML), extracted via regex, then POSTed to
`/web/index.php/auth/validate` alongside username/password. A successful
login is a `302` to `/dashboard/index` (verified live) — k6's own per-VU
cookie jar carries the session forward automatically to later requests in
the same iteration.

- `k6/login_test.js` — repeated login. Thresholds: `p(95)<2000ms`,
  `http_req_failed rate<0.01`. 5 VUs, 30s.
- `k6/create_employee_test.js` — login, then
  `POST .../api/v2/pim/employees` with a uniquely-generated name (same
  principle as the Python side), then best-effort delete so perf runs
  don't accumulate data. Thresholds: `p(95)<2500ms` (write path, expect
  slower), `rate<0.02`. 3 VUs, 30s.

Both scenarios deliberately run light load (3–5 VUs) — a considered choice
given this hits a shared public instance, not a limitation of the tooling.

```bash
make k6-login
make k6-create-employee
```

Reports land in `reports/k6/` — a `K6_WEB_DASHBOARD_EXPORT` HTML file and a
`--summary-export` JSON, both uploaded as CI artifacts by `k6-perf.yml`.

## 11. Known limitations / scope decisions

- The internal `/api/v2/pim/employees` endpoints are undocumented and
  unofficial — could change without notice on a future OrangeHRM demo
  update. UI-based assertions remain the reliable fallback throughout;
  the API is used specifically to satisfy the assignment's explicit
  "API-level verification" item, not as the primary test mechanism.
- Chromium only (`--browser chromium` is the default in the Makefile/CI) —
  a scope choice for a 3-day solo project, not a technical limitation of
  the framework (pytest-playwright supports `--browser firefox/webkit`
  identically).
- No per-worker isolation / multi-agency config — not needed, see "Key
  design decisions" above.
- Single real environment — see "Key design decisions" above.
- `pytest -n auto` parallelism in CI increases concurrent load against the
  shared demo instance; if that measurably increases flakiness over time,
  the mitigation is tuning `-n` down, not adding more retries.

## 12. Reviewer notes

- `utils/api_client.py`'s docstring documents three internal-API gotchas
  (wrong PUT route, DELETE body-not-query-params, required header) found
  only by capturing live network traffic — worth a look as evidence of how
  the "API-level verification" requirement was actually investigated, not
  assumed.
- `pages/oxd_locators.py`'s module docstring explains the label-locating
  approach and the two wrong approaches tried before it — useful context
  for `pages/components/login_details_section.py`, the first place the
  nested-radio-group ambiguity was hit.
- Section 8 above ("Reliability & flaky-test strategy") is written from
  real bugs hit and fixed during this build, not from general principles
  alone — the personal-details hydration race in particular.
