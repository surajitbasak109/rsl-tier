# Add Playwright to rsl-tier: a learning plan

This plan is for implementing browser rendering in small steps while learning what each part does. Work through one phase at a time. At each checkpoint, explain what you observed before moving on.

## Goal

Hell Hades may add its overall rating to the page with JavaScript. The current scraper uses `requests`, which downloads the initial HTML but does not run page JavaScript. We will keep `requests` as the fast first attempt. If its HTML lacks `#overall-rating .raid-rating span`, Playwright will open the public page in Chromium, wait for that element, and return the rendered HTML to the existing BeautifulSoup parsers.

The normal scrape output stays the same: `character.overall_rating` contains the number when available. No login, CAPTCHA handling, stealth plugins, or protection bypassing is part of this work. Keep the configured delay and use a browser only when the static HTML is missing the rating.

## How to use this plan

Ask the coding assistant to implement one phase at a time. Read the explanation, run the commands yourself, inspect the diff, and try the checkpoint before starting the next phase.

Suggested prompt:

```text
Implement Phase 1 only from PLAYWRIGHT-LEARNING-PLAN.md.
Explain each change and what I should learn from it.
Do not implement later phases.
Show the diff and how I can verify the checkpoint.
```

## Current project facts

- The project is Python 3.10+ and already uses `requests` and BeautifulSoup.
- `rsl_tier/scraper.py` fetches HTML in `fetch_html()` and parses it in `scrape_champion()`.
- The overall rating parser looks for `#overall-rating .raid-rating span`.
- Playwright has an official Python API. Its package and browser binaries are separate setup steps; installing the package alone does not install Chromium. See the [Python installation guide](https://playwright.dev/python/docs/intro) and [browser installation guide](https://playwright.dev/python/docs/browsers).

## Phase 0: Prove whether JavaScript is the cause

**Learn:** The difference between a server response and the browser's rendered DOM.

1. Make a small, temporary diagnostic that downloads one champion page with the current `fetch_html()`.
2. Print whether the static HTML contains `id="overall-rating"` and whether BeautifulSoup finds the rating selector.
3. In your normal browser, inspect the same element and check whether it appears after the page loads.
4. Do not print or commit the entire page HTML; it can be very large. A boolean and a short matching excerpt are enough.

**Checkpoint:** Record the result for the same URL in both the `requests` response and the browser DOM. Continue with Playwright if `requests` does not contain the element but the browser does. If both contain it, investigate the selector or fetch configuration before adding browser rendering.

## Phase 1: Install and run a tiny Playwright example

**Learn:** A browser, a page, navigation, selectors, and cleanup.

1. Add `playwright` to `project.dependencies` in `pyproject.toml`.
2. Reinstall the editable project and install Chromium:

   ```powershell
   python -m pip install -e .
   python -m playwright install chromium
   ```

3. Create a temporary learning script that opens one public champion page, waits for `#overall-rating .raid-rating span`, prints its text, and closes the browser in a `finally` block or context manager.
4. Use a finite navigation timeout and selector timeout. Report a clear error if the element never appears.

**Checkpoint:** The script prints a numeric rating and exits cleanly. Confirm it also exits cleanly for an invalid URL or a page where the selector is absent.

## Phase 2: Separate fetching from parsing

**Learn:** Keep the HTTP/browser mechanism separate from HTML parsing.

1. Keep `fetch_html(url, user_agent)` as the lightweight `requests` fetch.
2. Add a focused helper, such as `fetch_rendered_html(url, user_agent)`, responsible only for launching Chromium, navigating, waiting, reading `page.content()`, and closing resources.
3. Do not move champion parsing, store writes, or CLI prompts into either fetch helper.
4. Pass the configured User-Agent to the browser context where supported, so the fetch behavior is explicit.

**Checkpoint:** Both helpers return HTML text. Existing BeautifulSoup parsing functions accept either result without knowing which fetcher produced it.

## Phase 3: Add a narrow rendered-page fallback

**Learn:** Fallback logic and preserving a fast path.

1. Fetch with `requests` first.
2. Parse the static response and look for the exact overall-rating selector.
3. If the selector exists, parse normally and do not launch a browser.
4. If it is missing, use `fetch_rendered_html()` and parse the rendered HTML.
5. If the rendered page still has no rating, continue the scrape with no overall rating and emit a concise warning. Do not convert missing data into a zero.
6. Keep the existing timeout and error behavior understandable. A browser failure should be reported as a scrape failure or a clear missing-rating warning according to the implementation decision, not silently hidden.

**Checkpoint:** With a static fixture containing the selector, the browser helper is not called. With a fixture lacking it and a mocked rendered response containing it, `overall_rating` is parsed from the rendered response.

## Phase 4: Keep browser resources and sync behavior safe

**Learn:** Resource lifetime and batch work.

1. Ensure every launched browser closes if navigation, waiting, or parsing fails.
2. Keep `sync` behavior: process saved characters independently and continue after one character fails.
3. Keep the configured delay between champion scrapes. Do not add parallel scraping.
4. Print whether a scrape used static HTML or the browser fallback, plus the captured overall rating. This makes future debugging concrete.
5. Do not save raw HTML to the character JSON files.

**Checkpoint:** A mocked batch with one static success, one browser fallback success, and one browser failure reaches the end, closes resources, and reports each result.

## Phase 5: Regression checks and user setup docs

**Learn:** Test the boundary without depending on Hell Hades being online.

1. Use local HTML fixtures and mocked fetch helpers; no live network in automated checks.
2. Cover: static rating found; static rating absent then browser rating found; browser selector timeout; invalid rating text; and cleanup after an exception.
3. Verify `rsl-tier scrape`, `rsl-tier sync`, and `python -m rsl_tier --help` still work.
4. Document both installation commands because the Python package and browser binary are separate.
5. If Chromium is unavailable, show a helpful setup message that points to `python -m playwright install chromium`.

**Checkpoint:** A clean virtual environment can install the project, install Chromium, run local checks, and show CLI help.

## Design decisions to keep

- Use Playwright's Python API, not Node Puppeteer, to match this Python project. The official docs show the Python sync API and the browser-install step: [Playwright Python library](https://playwright.dev/python/docs/library), [browser setup](https://playwright.dev/python/docs/browsers).
- Use Chromium first; do not install Firefox or WebKit unless there is a real need.
- Keep `requests` as the first fetch and use the browser only if the rating is absent. This reduces startup cost for pages that already contain the data.
- Reuse the current BeautifulSoup selectors where possible. Browser rendering changes how HTML is obtained, not how the data model or JSON storage works.
- Respect Hell Hades' access rules, keep requests sequential, and retain the configured delay.

## Likely files changed during implementation

- `pyproject.toml`: add the Playwright Python dependency.
- `rsl_tier/scraper.py`: add the rendered HTML helper and narrow fallback.
- `README.md`: document dependency and browser installation.
- `tests/test_scraper.py` (if/when tests are added): mocked fetch and selector behavior.

Implement only the phase currently being learned. Do not change command names, JSON filenames, or stored field names as part of this work.
