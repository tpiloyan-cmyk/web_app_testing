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

    @staticmethod
    def _video_ready_js() -> str:
        return r"""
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

    def _has_live_indicator(self) -> bool:
        try:
            return self.live_indicator.first.is_visible(timeout=1000)
        except Exception:
            return False

    def _is_video_ready_in_any_frame(self) -> bool:
        for frame in self.page.frames:
            try:
                if bool(frame.evaluate(self._video_ready_js())):
                    return True
            except Exception:
                continue
        return False

    def _wait_until_playback_ready(self, timeout: int) -> bool:
        """
        Wait until the stream looks "ready" using Playwright-managed polling.

        Note: `wait_for_function` evaluates in the main frame only; on Twitch the
        player can also appear in iframes, so we fall back to a frame scan and/or
        a LIVE indicator check if the main-frame wait times out.
        """
        try:
            self.page.wait_for_function(self._video_ready_js(), timeout=timeout)
            return True
        except Exception:
            return self._has_live_indicator() or self._is_video_ready_in_any_frame()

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

                  const anyVisible = (selector) => {
                    try {
                      return Array.from(document.querySelectorAll(selector)).some(isVisible);
                    } catch (e) {
                      return false;
                    }
                  };

                  const bodyText = (document.body && document.body.innerText)
                    ? document.body.innerText.toLowerCase()
                    : "";
                  const hasSlug = Boolean(slug) && bodyText.includes(String(slug).toLowerCase());
                  if (hasSlug) return true;

                  const hasVideo = anyVisible('video') || anyVisible('[data-a-target="video-player"]');
                  const hasHeader = anyVisible('[data-a-target="stream-title"]') || anyVisible('h1') || anyVisible('h2');
                  const hasLive = anyVisible('[data-a-target="player-overlay-live-indicator"]') || anyVisible('[data-test-selector="live-indicator"]');

                  // "Chat" is hard to express as a stable CSS selector on Twitch;
                  // an XPath lookup is a reasonable fallback (check ANY visible match).
                  let hasChat = false;
                  try {
                    const snap = document.evaluate(
                      "//*[normalize-space(text())='Chat']",
                      document,
                      null,
                      XPathResult.ORDERED_NODE_SNAPSHOT_TYPE,
                      null
                    );
                    for (let i = 0; i < snap.snapshotLength; i++) {
                      if (isVisible(snap.snapshotItem(i))) {
                        hasChat = true;
                        break;
                      }
                    }
                  } catch (e) {
                    hasChat = false;
                  }

                  return hasVideo || hasHeader || hasLive || hasChat;
                }
                """,
                arg={"slug": channel_slug},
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

            if self._wait_until_playback_ready(timeout=timeout):
                return True

            if not attempt_start:
                return False

            # Try clicking the player to initiate playback, then re-check quickly.
            self.video_player.first.click()
            return self._wait_until_playback_ready(timeout=min(3000, timeout))
        except Exception:
            return False

    def take_screenshot(self, filename: str = "streamer_page.png"):
        self.page.wait_for_load_state("domcontentloaded")
        self.page.screenshot(path=filename, full_page=True)
