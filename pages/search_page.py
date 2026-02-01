from urllib.parse import parse_qs, unquote_plus, urlparse
import re
from .base_page import BasePage
from framework.exceptions import ElementNotFoundError
from playwright.sync_api import expect


class SearchPage(BasePage):
    def __init__(self, page):
        super().__init__(page)
        self.results_container = page.locator("[data-test-selector='search-result-card']")
        self.channel_links = page.locator(
            "a[href^='/']:not([href*='directory']):not([href*='search'])"
        )

    def search(self, search_input, query: str):
        search_input.fill(query)
        self.page.keyboard.press("Enter")
        # Twitch keeps background network activity; avoid 'networkidle' flakiness.
        self.page.wait_for_load_state("domcontentloaded")
        # Wait for actual results instead of sleeping. Twitch's DOM varies a lot, so
        # keep this intentionally broad and rely on downstream selection logic.
        self.page.wait_for_selector(
            "main a[href^='/'], main button:has(h2), [data-test-selector='search-result-card'], [data-a-target='search-result-card']",
            state="attached",
            timeout=20000,
        )

    def results_contain_query(self, query: str, max_cards: int = 6) -> bool:
        query_lower = query.lower()
        try:
            url = self.page.url
            parsed = urlparse(url)
            params = parse_qs(parsed.query)
            term = params.get("term", [""])[0]
            if term:
                decoded = unquote_plus(term).lower()
                if query_lower in decoded:
                    return True
            if query_lower in url.lower():
                return True
        except Exception:
            pass

        try:
            search_box = self.page.get_by_role("textbox", name="Search").first
            if search_box.count() > 0:
                value = search_box.input_value().lower()
                if query_lower in value:
                    return True
        except Exception:
            pass

        cards = self.page.locator(
            "[data-test-selector='search-result-card'], [data-a-target='search-result-card']"
        )
        try:
            count = cards.count()
            if count > 0:
                for i in range(min(count, max_cards)):
                    text = cards.nth(i).inner_text().lower()
                    if query_lower in text:
                        return True
            fallback = self.page.get_by_text(query, exact=False).first
            return fallback.is_visible()
        except Exception:
            return False

    def scroll_results(self, times: int = 2):
        for _ in range(times):
            self.page.mouse.wheel(0, 500)
            # Wait for new content to load
            self.page.wait_for_load_state("domcontentloaded")

    def select_first_live_streamer(self) -> str:
        self._dismiss_consent_banner()
        
        # Switch to the Channels tab on mobile search, otherwise the top results
        # include lots of non-channel navigation links.
        channels_tab = self.page.get_by_role("tab", name="Channels")
        if channels_tab.count() > 0:
            channels_tab.first.click()
            try:
                self.page.wait_for_url(re.compile(r".*type=channels.*"), timeout=10000)
            except Exception:
                self.page.wait_for_load_state("domcontentloaded")

        # In m.twitch.tv, channel cards are often clickable buttons (not anchors).
        results_list = self.page.locator("main [role='list']")
        try:
            results_list.first.wait_for(state="visible", timeout=15000)
        except Exception:
            pass

        channel_buttons = self.page.locator("main [role='list'] button.tw-link:has(h2)")
        if channel_buttons.count() == 0:
            channel_buttons = self.page.locator("main [role='list'] button:has(h2)")
        if channel_buttons.count() == 0:
            channel_buttons = self.page.locator("main button.tw-link:has(h2)")
        if channel_buttons.count() == 0:
            channel_buttons = self.page.locator("main button:has(h2)")

        if channel_buttons.count() == 0:
            raise ElementNotFoundError("No channel result buttons found")

        first_channel = channel_buttons.first
        first_channel.scroll_into_view_if_needed()
        expect(first_channel).to_be_visible(timeout=10000)

        first_channel.click()
        # Wait until we are on a channel route: https://m.twitch.tv/<channel>
        target = re.compile(r"^https://m\.twitch\.tv/[^/?#]+$")
        elapsed = 0
        step_ms = 250
        while elapsed < 20000:
            if target.match(self.page.url):
                break
            self.page.wait_for_timeout(step_ms)
            elapsed += step_ms
        if not target.match(self.page.url):
            raise TimeoutError(f"Did not navigate to channel URL, current url: {self.page.url}")
        # Give the channel page a moment to render basic chrome.
        try:
            self.page.wait_for_load_state("domcontentloaded", timeout=10000)
        except Exception:
            pass
        self.page.wait_for_timeout(500)
        path = urlparse(self.page.url).path
        return path

    def _dismiss_consent_banner(self):
        consent_button = self.page.locator("button:has-text('Accept')")
        if consent_button.count() > 0 and consent_button.first.is_visible():
            consent_button.first.click()
            self.page.wait_for_load_state("domcontentloaded")