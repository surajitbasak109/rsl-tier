# rsl-tier

A command-line viewer for Raid: Shadow Legends champion ratings. Champion pages are scraped from Hell Hades and saved as JSON under `~/.config/rsl-tier`.

## Install

Create and activate a virtual environment.

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Linux or macOS:

```bash
python -m venv .venv
source .venv/bin/activate
```

Install the project and its Python dependencies, then install Playwright's Chromium browser:

```bash
python -m pip install -e .
python -m playwright install chromium
```

Playwright's Python package and browser binary are separate installs. If scraping reports that Chromium is missing, run the second command above.

## Run

Start the interactive menu:

```bash
rsl-tier
```

Or run a command directly:

```bash
rsl-tier scrape https://hellhades.com/raid/champions/mithrala-lifebane
rsl-tier sync
rsl-tier list
rsl-tier show mithrala-lifebane
```

The menu's **Sync** option re-scrapes saved champions from their stored source URLs. Scraping tries a normal HTTP request first. If the overall rating is absent from that HTML, it opens the page with Playwright and reads the rendered HTML. Requests are sequential and use the configured delay.

Champion records include a `summary` field with the Hell Hades overview text when available. Arena roles, optional Live Arena rates, selected masteries, blessings, and relic recommendations are also stored in separate fields when present. The `summary` fetch option is enabled by default; use `rsl-tier config` to adjust fetch options.

The equivalent Python module entry point is:

```bash
python -m rsl_tier
```

## Run local checks

The scraper checks use local HTML and mocked fetchers; they do not contact Hell Hades.

```bash
python -m unittest discover -s tests -v
```

To try the browser selector against a public champion page:

```bash
python scripts/learn_playwright.py https://hellhades.com/raid/champions/mithrala-lifebane
```
