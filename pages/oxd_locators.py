"""
Small locator helpers for OrangeHRM's "oxd" component library, verified live
against the demo instance (see README "Key design decisions"):

- oxd renders each field's <label> as a descendant of the SAME
  `.oxd-input-group` wrapper as its input, not `for`-bound to it -- so
  Playwright's get_by_label() does not match. `_group_of(label)` finds the
  CLOSEST `.oxd-input-group` ancestor of the exact-text label (an XPath
  reverse-axis `ancestor::` walk, equivalent to DOM's own `closest()`).
  This specific "closest ancestor" framing matters: radio-button pairs
  (Enabled/Disabled) sit in NESTED `.oxd-input-group` elements, so a
  "group whose descendants contain this text" filter ambiguously matches
  both the specific option's group and its parent group; a plain "go up one
  parent" from the label also fails because the label isn't the group's
  direct child. Only "nearest matching ancestor" resolves correctly.
- Custom <select>/autocomplete dropdowns are portaled to <body> when open,
  outside the field's own container, so the opened option list is located
  from `page`, not from the field's own group.
- The autocomplete dropdown briefly shows a "Searching...." placeholder
  option before real results arrive -- fill_autocomplete() filters that out
  explicitly and waits for the real, matching option to appear (auto-retry),
  rather than a fixed sleep.
"""

from playwright.sync_api import Locator, Page

_CLOSEST_GROUP_XPATH = (
    "xpath=ancestor::*[contains(concat(' ', normalize-space(@class), ' '), ' oxd-input-group ')][1]"
)


def _group_of(page: Page, label: str) -> Locator:
    return page.get_by_text(label, exact=True).locator(_CLOSEST_GROUP_XPATH)


def group_input(page: Page, label: str) -> Locator:
    return _group_of(page, label).locator("input, textarea").first


def group_radio(page: Page, label: str) -> Locator:
    return _group_of(page, label).locator("input[type=radio]").first


def select_option(page: Page, group_label: str, option_text: str) -> None:
    _group_of(page, group_label).locator(".oxd-select-text").click()
    page.get_by_role("option", name=option_text, exact=True).click()


def fill_autocomplete(page: Page, group_label: str, query: str, option_text: str) -> None:
    _group_of(page, group_label).locator("input").fill(query)
    option = page.locator(".oxd-autocomplete-option").filter(has_text=option_text)
    option.first.wait_for(state="visible")
    option.first.click()
