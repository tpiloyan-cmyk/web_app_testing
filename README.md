# Web App Testing – Playwright + Pytest

## Overview
This project demonstrates a **robust automated testing framework** for Twitch web application (mobile viewport) using **Python, Playwright, and Pytest**.  
It includes **UI and API tests**, **Allure reporting**, and a **Page Object Model** design for maintainability and scalability.

---

## Project Structure

web_app_testing/
│
├─ framework/
│ ├─ init.py
| ├─ api_client.py
│ └─ logger.py # centralized logging
│
├─ pages/
│ ├─ init.py
│ ├─ base_page.py # common helpers: click, wait
│ ├─ home_page.py # browse + search input
│ ├─ search_page.py # type, scroll, select streamer
│ └─ streamer_page.py # screenshot, verification
│
├─ tests/
│ ├─ ui/
│ │ └─ test_twitch_mobile.py
│ └─ api/
│ └─ test_twitch_api_contract.py
│
├─ requirements.txt
├─ README.md
├─ conftest.py # browser, page, API client fixtures
├─ streamer_page.png # Required screenshot
└─ .gitignore


---

## Features

- **Page Object Model**: clean separation of pages and actions
- **Dynamic selectors** for Twitch UI
- **Popup handling**: consent banners and modals
- **Robust scrolling & network waits** to reduce flakiness
- **Mobile emulation**: Pixel 5 viewport + user-agent
- **Full-page screenshots** for reporting
- **Allure reporting**: steps, screenshots, and attachments
- **Logging**: optional debug and fallback info

---

## Setup & Installation

Copy-paste these commands to set up the project from scratch:

```bash
# Clone repository
git clone https://github.com/<your-username>/web-app-testing-playwright.git
cd web-app-testing

# Create virtual environment
python -m venv .venv
.venv\Scripts\activate      # Windows
source .venv/bin/activate   # macOS/Linux

# Install dependencies
pip install -r requirements.txt

# Install Playwright browsers
playwright install

# Install Allure CLI (reporting)
# Download from https://github.com/allure-framework/allure2/releases
# Add 'bin/' folder to your PATH
# Ensure Java is installed (java -version)

# Run all tests with Allure reporting
pytest -v --alluredir=allure-results

# Serve Allure report in browser
allure serve allure-results

# Optional: run only UI tests
pytest -m ui -v --alluredir=allure-results

---

## Artifacts (screenshots + traces)

- Screenshots are written to `artifacts/screenshots/` (always on failure; optionally on success via `ALWAYS_SCREENSHOT=1`).
- Playwright traces are written to `artifacts/traces/` as `.zip` files (saved for both passing and failing tests when `TRACE_ENABLED=1`).
