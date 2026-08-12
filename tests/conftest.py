from pathlib import Path

from _pytest.terminal import TerminalReporter
from playwright.sync_api import expect

pytest_plugins = [
    "fixtures.auth_fixtures",
    "fixtures.employee_fixtures",
    "fixtures.user_fixtures",
]

# Playwright's expect() default timeout (5s) is too tight for a live, shared
# public demo instance under real-world network conditions -- raised once,
# globally, rather than passing timeout= to every individual assertion.
expect.set_options(timeout=15_000)

# Screenshot-on-failure/video-on-failure/trace-on-failure are handled by
# pytest-playwright's own built-in --screenshot/--video/--tracing flags (set
# as defaults in pyproject.toml addopts) -- no hand-rolled capture code here.

# Mirrors bumblebee's `download/!failed_tests.log`: after a run with
# failures, this holds a ready-to-paste `-k` expression so the failing
# subset can be re-run without re-running the whole suite (`make
# rerun-failed`). A flat file, not pytest's own --lf cache, so it survives
# being copied out of a CI artifact and reused on a different machine.
FAILED_TESTS_LOG = Path("reports/failed_tests.log")


def pytest_sessionstart() -> None:
    FAILED_TESTS_LOG.parent.mkdir(parents=True, exist_ok=True)
    FAILED_TESTS_LOG.unlink(missing_ok=True)


def pytest_terminal_summary(terminalreporter: TerminalReporter) -> None:
    failed_reports = terminalreporter.stats.get("failed", []) + terminalreporter.stats.get("error", [])
    if not failed_reports:
        return
    test_names = sorted({report.nodeid.split("::")[-1] for report in failed_reports})
    FAILED_TESTS_LOG.write_text(" or ".join(test_names))
