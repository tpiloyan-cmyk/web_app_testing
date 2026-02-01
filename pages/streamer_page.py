from .base_page import BasePage
from urllib.parse import urlparse


class StreamerPage(BasePage):
    def __init__(self, page):
        super().__init__(page)
        # Locators for streamer page elements
        self.video_player = page.locator("video, [data-a-target='video-player']")
        self.channel_header = page.locator("[data-a-target='stream-title'], h1, h2")
        self.live_indicator = page.locator(
            "[data-a-target='player-overlay-live-indicator'], [data-test-selector='live-indicator']"
        )
        self.chat_label = page.locator("text=Chat").first

    def is_loaded(self, timeout: int = 15000) -> bool:
        """Verify the streamer page has loaded by checking for key elements."""
        try:
            # Avoid `networkidle` on Twitch (continuous background activity).
            self.page.wait_for_load_state("domcontentloaded")

            channel_slug = urlparse(self.page.url).path.strip("/").lower()

            # Deterministic wait without manual polling: delegate the polling to
            # Playwright via `wait_for_function`.
            #
            # This mirrors the previous "any signal within timeout" behavior:
            # - Channel slug appears in rendered text, OR
            # - A visible video/header/live indicator/chat label appears.
            self.page.wait_for_function(
                """
                ({ slug }) => {
                  const isVisible = (el) => {
                    if (!el) return false;
                    const style = window.getComputedStyle(el);
                    if (!style) return false;
                    if (style.visibility === 'hidden' || style.display === 'none') return false;
                    return el.getClientRects().length > 0;
                  };

                  const bodyText = (document.body && document.body.innerText)
                    ? document.body.innerText.toLowerCase()
                    : "";
                  const hasSlug = Boolean(slug) && bodyText.includes(String(slug).toLowerCase());
                  if (hasSlug) return true;

                  const video = document.querySelector('video, [data-a-target="video-player"]');
                  const header = document.querySelector('[data-a-target="stream-title"], h1, h2');
                  const live = document.querySelector('[data-a-target="player-overlay-live-indicator"], [data-test-selector="live-indicator"]');

                  // "Chat" is hard to express as a stable CSS selector on Twitch;
                  // an XPath lookup is a reasonable fallback.
                  let chat = null;
                  try {
                    chat = document.evaluate(
                      "//*[normalize-space(text())='Chat']",
                      document,
                      null,
                      XPathResult.FIRST_ORDERED_NODE_TYPE,
                      null
                    ).singleNodeValue;
                  } catch (e) {
                    chat = null;
                  }

                  return isVisible(video) || isVisible(header) || isVisible(live) || isVisible(chat);
                }
                """,
                {"slug": channel_slug},
                timeout=timeout,
            )
            return True
        except Exception:
            return False

    def is_playing(self, timeout: int = 15000, attempt_start: bool = True) -> bool:
        """Verify that the stream video is ready/playing (autoplay safe)."""
        try:
            # Twitch pages often keep background network activity; avoid 'networkidle' flakiness.
            self.page.wait_for_load_state("domcontentloaded")
            self.video_player.first.wait_for(state="visible", timeout=timeout)

            def _playing_state() -> bool:
                return bool(
                    self.page.evaluate(
                        """
                        () => {
                            const video = document.querySelector('video');
                            if (!video) return false;
                            const ready = video.readyState >= 2;
                            const dur = video.duration;
                            const hasDuration = dur === Infinity || (Number.isFinite(dur) && dur > 0);
                            const hasBuffer = video.buffered && video.buffered.length > 0;
                            const progressed = video.currentTime > 0;
                            const playing = !video.paused;
                            // Autoplay can be blocked; treat "ready with duration" as acceptable.
                            return ready && (progressed || playing || hasBuffer || hasDuration);
                        }
                        """
                    )
                )

            def _any_frame_playing_state() -> bool:
                for frame in self.page.frames:
                    try:
                        ok = frame.evaluate(
                            """
                            () => {
                                const video = document.querySelector('video');
                                if (!video) return false;
                                const ready = video.readyState >= 2;
                                const dur = video.duration;
                                const hasDuration = dur === Infinity || (Number.isFinite(dur) && dur > 0);
                                const hasBuffer = video.buffered && video.buffered.length > 0;
                                const progressed = video.currentTime > 0;
                                const playing = !video.paused;
                                return ready && (progressed || playing || hasBuffer || hasDuration);
                            }
                            """
                        )
                        if ok:
                            return True
                    except Exception:
                        continue
                return False

            def _has_live_indicator() -> bool:
                try:
                    return self.live_indicator.first.is_visible(timeout=1000)
                except Exception:
                    return False

            elapsed = 0
            step_ms = 500
            while elapsed < timeout:
                if _playing_state() or _any_frame_playing_state() or _has_live_indicator():
                    return True
                self.page.wait_for_timeout(step_ms)
                elapsed += step_ms

            if attempt_start:
                # Try clicking the player to initiate playback, then re-check.
                self.video_player.first.click()
                self.page.wait_for_timeout(1000)
                return _playing_state() or _any_frame_playing_state() or _has_live_indicator()

            return False
        except Exception:
            return False

    def take_screenshot(self, filename: str = "streamer_page.png"):
        self.page.wait_for_load_state("domcontentloaded")
        self.page.screenshot(path=filename, full_page=True)
