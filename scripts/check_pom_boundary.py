"""
Enforces the Page Object Model boundary in test files: tests must not drive
the DOM directly via page.<action>() -- use a page object method instead.
page.goto()/page.wait_for_load_state()/page.wait_for_url() are exempted
(navigation/waiting is fine directly in tests).

Lightweight custom AST-based check (mirrors demoblaze-automation-python's
scripts/check_pom_boundary.py) -- matches on bare identifiers named `page`
or `admin_page` (this repo's two raw Playwright Page fixtures), not
type-aware.
"""

import ast
import sys
from pathlib import Path
from typing import List

BANNED_METHODS = {
    "click",
    "fill",
    "check",
    "uncheck",
    "select_option",
    "hover",
    "dblclick",
    "tap",
    "type",
}
RAW_PAGE_NAMES = {"page", "admin_page"}
ALLOWED_ON_RAW_PAGE = {"goto", "wait_for_load_state", "wait_for_url", "wait_for_timeout"}


def check_file(path: Path) -> List[str]:
    tree = ast.parse(path.read_text(), filename=str(path))
    violations = []
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr in BANNED_METHODS
            and node.func.attr not in ALLOWED_ON_RAW_PAGE
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id in RAW_PAGE_NAMES
        ):
            violations.append(
                f"{path}:{node.lineno}: {node.func.value.id}.{node.func.attr}() called directly -- "
                f"add or use a page object method instead. page.goto()/wait_for_* is fine."
            )
    return violations


def main() -> int:
    all_violations = [v for f in sorted(Path("tests").rglob("test_*.py")) for v in check_file(f)]
    for violation in all_violations:
        print(violation)
    return 1 if all_violations else 0


if __name__ == "__main__":
    sys.exit(main())
