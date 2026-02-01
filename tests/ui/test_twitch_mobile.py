import pytest
import allure
from pages.home_page import HomePage
from pages.search_page import SearchPage
from pages.streamer_page import StreamerPage

@pytest.mark.ui
@allure.feature("Mobile Streaming")
@allure.story("Search and View Streamer")
class TestTwitchMobile:

    @pytest.mark.parametrize("game", ["StarCraft II"])
    def test_search_and_view_streamer(self, page, config, game):
        home = HomePage(page)
        search = SearchPage(page)
        streamer = StreamerPage(page)

        with allure.step("Open Twitch mobile site"):
            home.open(config.base_url)
            assert page.title(), "Page should have a title"

        with allure.step("Navigate to search"):
            search_input = home.open_search()
            assert search_input.is_visible(), "Search input should be visible"

        with allure.step(f"Search for {game}"):
            search.search(search_input, game)
            assert search.results_contain_query(game), "Search results should match the query"

        with allure.step("Scroll and select streamer"):
            search.scroll_results(times=2)
            channel_href = search.select_first_live_streamer()
            assert channel_href, "Channel link should have an href"
            assert channel_href != "/", "Should navigate to a specific channel (not home)"
            page.wait_for_url(f"**{channel_href}*", timeout=15000, wait_until="domcontentloaded")
            assert channel_href in page.url, "URL should match the selected channel"

        with allure.step("Verify streamer page loaded"):
            # Wait for video player or channel info
            assert streamer.is_loaded(), "Streamer page should load"
            # Playback can be blocked by autoplay/bot protection on m.twitch.tv.
            if config.require_playback:
                assert streamer.is_playing(), "Stream video should be playing"
            allure.attach(
                page.screenshot(),
                name="streamer_page",
                attachment_type=allure.attachment_type.PNG
            )