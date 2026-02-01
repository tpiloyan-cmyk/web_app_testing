from .base_page import BasePage
from framework.exceptions import ElementNotFoundError
from playwright.sync_api import expect


class HomePage(BasePage):
    def __init__(self, page):
        super().__init__(page)
        self.browse_link = page.get_by_role("link", name="Browse")
        self.search_input = page.get_by_role("textbox", name="Search")

    def open(self, url: str):
        # Twitch is highly dynamic; 'networkidle' can be flaky due to ongoing requests.
        self.page.goto(url, wait_until="domcontentloaded")
        # Wait for a stable page signal we can interact with.
        try:
            expect(self.browse_link.first).to_be_visible(timeout=15000)
        except Exception:
            expect(self.search_input.first).to_be_visible(timeout=15000)

    def open_search(self):
        """Click Browse and return the search input locator."""
        # Wait for and click Browse
        if self.browse_link.count() == 0:
            raise ElementNotFoundError("Browse button not found")
        
        self.browse_link.first.click()
        
        # Wait for search input to be actionable (not hardcoded timeout)
        search_input = self.search_input.or_(
            self.page.locator("input[placeholder='Search']")
        ).first
        
        expect(search_input).to_be_visible(timeout=10000)
        search_input.click()
        return search_input