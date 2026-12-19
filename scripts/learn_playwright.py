"""Learning exercise: read the rendered Hell Hades overall rating with Playwright."""

import argparse
import sys

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright


RATING_SELECTOR = "#overall-rating .raid-rating span"


def main():
    parser = argparse.ArgumentParser(
        description="Open a champion page and print its rendered overall rating."
    )
    parser.add_argument("url", help="Public Hell Hades champion page URL")
    args = parser.parse_args()

    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            try:
                page = browser.new_page(
                    user_agent="rsl-tier/0.1 (Playwright learning check)"
                )
                page.goto(args.url, wait_until="domcontentloaded", timeout=20_000)

                rating = page.locator(RATING_SELECTOR)
                rating.wait_for(state="visible", timeout=15_000)
                print(f"Rendered overall rating: {rating.inner_text().strip()}")
            finally:
                browser.close()
    except PlaywrightTimeoutError:
        print(
            f"The rating selector {RATING_SELECTOR!r} did not appear before timeout.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
