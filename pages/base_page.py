from playwright.sync_api import Page, Locator, expect
from typing import Optional
import allure

class BasePage:
    def __init__(self, page: Page):
        self.page = page

    def click_element(self, locator: Locator, timeout: int = 10000):
        expect(locator).to_be_visible(timeout=timeout)
        locator.click()

    def wait_for_element(self, locator: Locator, timeout: int = 10000) -> Locator:
        expect(locator).to_be_visible(timeout=timeout)
        return locator

    def get_text(self, locator: Locator) -> str:
        return locator.inner_text()

    def is_visible(self, locator: Locator, timeout: int = 5000) -> bool:
        try:
            expect(locator).to_be_visible(timeout=timeout)
            return True
        except AssertionError:
            return False

    def screenshot(self, name: str = "screenshot"):
        allure.attach(
            self.page.screenshot(),
            name=name,
            attachment_type=allure.attachment_type.PNG
        )