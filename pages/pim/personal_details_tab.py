from playwright.sync_api import Page, expect


class PersonalDetailsTab:
    def __init__(self, page: Page) -> None:
        self.page = page
        self.first_name_input = page.locator('input[name="firstName"]')
        self.middle_name_input = page.locator('input[name="middleName"]')
        self.last_name_input = page.locator('input[name="lastName"]')
        # Two Save buttons exist on this page (Personal Details block +
        # Custom Fields block further down) -- assuming Personal Details'
        # is simply .first was unreliable (verified live: updates were
        # sometimes lost). Explicitly the first Save button that appears
        # AFTER the last name field in the DOM, so it's unambiguously
        # Personal Details' own, regardless of what else precedes it.
        self.save_button = self.last_name_input.locator(
            "xpath=following::button[normalize-space(.)='Save'][1]"
        )

    def assert_loaded(self) -> None:
        expect(self.first_name_input).to_be_visible()

    def update_last_name(self, value: str) -> None:
        self.last_name_input.fill(value)
        # wait_for_load_state("networkidle") was unreliable here (verified
        # live: the update was sometimes lost) -- this is a single-page-app
        # AJAX save, not a navigation, so it doesn't necessarily register as
        # a "network idle" transition Playwright waits for correctly. Wait
        # for the actual save response instead: PUT .../personal-details is
        # the real endpoint this Save button calls (confirmed live), so
        # this ties the wait to the save genuinely completing rather than a
        # generic network-quiet heuristic.
        with self.page.expect_response(lambda r: "/personal-details" in r.url and r.request.method == "PUT"):
            self.save_button.click()

    def read_names(self) -> tuple[str, str, str]:
        return (
            self.first_name_input.input_value(),
            self.middle_name_input.input_value(),
            self.last_name_input.input_value(),
        )
