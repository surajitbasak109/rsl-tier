"""Inspect the rendered text and HTML matched by a CSS selector."""

import argparse
import sys

from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright


def main():
    parser = argparse.ArgumentParser(
        description="Open a public page and inspect elements matched by a CSS selector."
    )
    parser.add_argument("url", help="Page URL")
    parser.add_argument("selector", help="CSS selector to inspect")
    parser.add_argument("--timeout", type=int, default=15_000,
                        help="Selector wait timeout in milliseconds (default: 15000)")
    parser.add_argument("--max-chars", type=int, default=5000,
                        help="Maximum text and HTML characters per match (default: 5000)")
    args = parser.parse_args()
    if args.timeout <= 0 or args.max_chars <= 0:
        parser.error("--timeout and --max-chars must be greater than zero")

    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            try:
                page = browser.new_page(user_agent="rsl-tier/0.1 (selector inspection)")
                page.goto(args.url, wait_until="domcontentloaded", timeout=20_000)
                matches = page.locator(args.selector)
                try:
                    matches.first.wait_for(state="attached", timeout=args.timeout)
                except PlaywrightTimeoutError:
                    print(f"No element matched {args.selector!r} within {args.timeout} ms.")
                    return 1

                count = matches.count()
                print(f"Selector: {args.selector}\nMatches: {count}")
                for index in range(count):
                    element = matches.nth(index)
                    text = element.inner_text().strip()
                    markup = element.evaluate("element => element.outerHTML")
                    print(f"\n--- Match {index + 1}: text ---")
                    print(_truncate(text, args.max_chars))
                    print(f"\n--- Match {index + 1}: HTML ---")
                    print(_truncate(markup, args.max_chars))
            finally:
                browser.close()
    except Exception as error:
        print(f"Could not inspect page: {error}", file=sys.stderr)
        return 1
    return 0


def _truncate(value, limit):
    if len(value) <= limit:
        return value
    return value[:limit] + f"\n... truncated ({len(value) - limit} more characters)"


if __name__ == "__main__":
    raise SystemExit(main())
