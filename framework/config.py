from dataclasses import dataclass
import os
from pathlib import Path


def _env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "y", "on"}


@dataclass(frozen=True)
class Config:
    base_url: str
    headless: bool
    viewport_width: int
    viewport_height: int
    user_agent: str
    artifacts_dir: Path
    trace_enabled: bool
    trace_screenshots: bool
    trace_snapshots: bool
    require_playback: bool
    always_screenshot: bool

    @property
    def viewport(self) -> dict:
        return {"width": self.viewport_width, "height": self.viewport_height}

    @classmethod
    def from_env(cls) -> "Config":
        return cls(
            base_url=os.getenv("BASE_URL", "https://www.twitch.tv"),
            headless=_env_bool("HEADLESS", False),
            viewport_width=int(os.getenv("VIEWPORT_WIDTH", "414")),
            viewport_height=int(os.getenv("VIEWPORT_HEIGHT", "896")),
            user_agent=os.getenv(
                "USER_AGENT",
                "Mozilla/5.0 (Linux; Android 10; Pixel 5) AppleWebKit/537.36",
            ),
            artifacts_dir=Path(os.getenv("ARTIFACTS_DIR", "artifacts")),
            trace_enabled=_env_bool("TRACE_ENABLED", True),
            trace_screenshots=_env_bool("TRACE_SCREENSHOTS", True),
            trace_snapshots=_env_bool("TRACE_SNAPSHOTS", True),
            require_playback=_env_bool("REQUIRE_PLAYBACK", False),
            always_screenshot=_env_bool("ALWAYS_SCREENSHOT", False),
        )
