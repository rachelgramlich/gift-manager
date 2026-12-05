# /// script
# requires-python = ">=3.12"
# dependencies = ["playwright==1.65.3"]
# ///
"""Visit the deployed app in a real browser so Streamlit Community Cloud keeps it awake.

Community Cloud puts an app to sleep after 12 hours with no visitors. A plain HTTP
request doesn't count: the server answers any GET with a static HTML shell, and only
the browser-side JavaScript in that shell opens the session that counts as a visit.
So this opens the page in headless Chromium, clicks "Yes, get this app back up!" if
the app is already asleep, and stays on the page long enough for the session to start.

Usage: uv run scripts/keep_awake.py https://<app>.streamlit.app
"""

import sys

from playwright.sync_api import Page, sync_playwright

WAKE_BUTTON = "Yes, get this app back up!"
# How long to stay on the page so the app's session registers as a visit.
STAY_MS = 30_000
# How long a sleeping app can take to boot after the wake button is clicked.
WAKE_MS = 120_000


def find_wake_button(page: Page):
    """Return the wake button if it is on the page or in any of its frames, else None."""
    for frame in page.frames:
        button = frame.get_by_role("button", name=WAKE_BUTTON)
        if button.count() > 0:
            return button.first
    return None


def visit(url: str) -> str:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(url, wait_until="domcontentloaded", timeout=120_000)
        page.wait_for_timeout(10_000)

        button = find_wake_button(page)
        if button is None:
            page.wait_for_timeout(STAY_MS)
            status = "awake"
        else:
            button.click()
            # Wait for the wake button to go away, then stay a while on the running app.
            page.wait_for_timeout(WAKE_MS)
            if find_wake_button(page) is not None:
                browser.close()
                raise SystemExit(f"{url}: clicked the wake button but the app is still asleep")
            page.wait_for_timeout(STAY_MS)
            status = "was asleep, woke it"
        browser.close()
        return status


def main() -> None:
    if len(sys.argv) != 2 or not sys.argv[1].startswith("https://"):
        raise SystemExit("usage: keep_awake.py https://<app>.streamlit.app")
    url = sys.argv[1]
    print(f"{url}: {visit(url)}")


if __name__ == "__main__":
    main()
