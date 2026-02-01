import os
from pathlib import Path
import pytest
from playwright.sync_api import sync_playwright
from framework.config import Config

@pytest.fixture(scope="session")
def config() -> Config:
    return Config.from_env()


@pytest.fixture(scope="session")
def browser(config: Config):
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=config.headless)
        yield browser
        browser.close()

@pytest.fixture(scope="function")
def context(browser, request, config: Config):
    context = browser.new_context(
        viewport=config.viewport,
        user_agent=config.user_agent,
        is_mobile=True,
        has_touch=True,
    )
    if config.trace_enabled:
        context.tracing.start(
            screenshots=config.trace_screenshots,
            snapshots=config.trace_snapshots,
        )
    yield context

    artifacts_dir = Path(config.artifacts_dir)
    # Ensure artifacts always land under the project root, even if pytest is
    # invoked from another working directory (e.g. VS Code, CI).
    if not artifacts_dir.is_absolute():
        artifacts_dir = Path(str(request.config.rootpath)) / artifacts_dir
    traces_dir = artifacts_dir / "traces"
    traces_dir.mkdir(parents=True, exist_ok=True)

    safe_name = request.node.name.replace(os.sep, "_")

    if config.trace_enabled:
        failed = bool(getattr(request.node, "rep_call", None) and request.node.rep_call.failed)
        trace_path = traces_dir / (f"{safe_name}_FAILED.zip" if failed else f"{safe_name}.zip")
        context.tracing.stop(path=str(trace_path))

    context.close()

@pytest.fixture(scope="function")
def page(context, request, config: Config):
    page = context.new_page()
    yield page
    artifacts_dir = Path(config.artifacts_dir)
    # Ensure artifacts always land under the project root, even if pytest is
    # invoked from another working directory (e.g. VS Code, CI).
    if not artifacts_dir.is_absolute():
        artifacts_dir = Path(str(request.config.rootpath)) / artifacts_dir
    screenshots_dir = artifacts_dir / "screenshots"
    screenshots_dir.mkdir(parents=True, exist_ok=True)

    safe_name = request.node.name.replace(os.sep, "_")

    if config.always_screenshot:
        page.screenshot(path=str(screenshots_dir / f"{safe_name}.png"))

    # Screenshot + trace on failure
    if getattr(request.node, "rep_call", None) and request.node.rep_call.failed:
        page.screenshot(path=str(screenshots_dir / f"{safe_name}_FAILED.png"))
    page.close()

@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    setattr(item, f"rep_{rep.when}", rep)