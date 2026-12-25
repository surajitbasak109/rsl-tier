# rsl-tier

A champion scraper and static frontend for Raid: Shadow Legends. Champion data is saved as JSON under `frontend/public/data`, where the Vite frontend can load it directly and Netlify includes it in the published site. User settings and scrape jobs remain under `~/.config/rsl-tier`.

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
rsl-tier gui
```

## Convert PNG images to SVG

The `png-to-svg` command uses VTracer. Give it one PNG and an SVG output path:

```powershell
png-to-svg .\artwork.png .\out\artwork.svg
```

Or give it an input directory and an output directory. It searches subdirectories
recursively and keeps the same relative directory structure:

```powershell
png-to-svg .\png-files .\svg-files
```

Useful options include `--mode spline|polygon|pixel`, `--filter-speckle 4`,
`--max-colors 16`, `--simplify 1.5`, and `--optimize 0|1|2`. Smooth spline
tracing, stacked layers, and SVG cleanup are the defaults. Run
`png-to-svg --help` for all options. You can also run it without installing
the console script using `python -m rsl_tier.vectorize INPUT OUTPUT`.

Each scrape writes one full champion file under `frontend/public/data/characters/` and updates the `champions.json` manifest. `characters.json` and `ratings.json` remain as compact summary indexes: the first contains basic champion display fields, and the second contains only character ID, stage ID, stage name, group, and score. The full skills, gear, summaries, and other champion details stay in the individual files. The small `stages.json` store remains for shared stage display names. Existing aggregate character and rating files are migrated into the champion files and rewritten as compact summaries.

## Netlify frontend

The frontend uses React and Vite. Start it locally from the project root:

```powershell
cd frontend
npm install
npm run dev
```

The collection is at `/`. Selecting a champion opens `/champions/<champion-id>` (for example `/champions/gnut`). Unknown champion IDs and unknown routes show a 404 screen. Champion details are split into reusable components for the profile, ratings, gear, skills, masteries, arena information, blessings, relics, aura, and tip.

Netlify uses the included `netlify.toml` to build `frontend/dist`. Scrape champions before deploying so the files in `frontend/public/data` are included in the published site. Re-run the build and deploy after updating champion JSON; a deployed static site does not update itself when local files change.

The menu's **Sync** option re-scrapes saved champions from their stored source URLs. Scraping tries a normal HTTP request first. If the overall rating is absent from that HTML, it opens the page with Playwright and reads the rendered HTML. Requests are sequential and use the configured delay.

Champion records include a `summary` field with the Hell Hades overview text when available. Arena roles, optional Live Arena rates, selected masteries, blessings, and relic recommendations are also stored in separate fields when present. The `summary` fetch option is enabled by default; use `rsl-tier config` to adjust fetch options.

## Local champion viewer

Generate and open a standalone HTML snapshot of your saved champions:

```bash
rsl-tier gui
```

The viewer supports name search, faction and affinity filters, sorting, and champion details. Run the command again after scraping or syncing to refresh the snapshot. To choose another output file or generate it without opening a browser:

```bash
rsl-tier gui --output ./tier-list.html --no-open
```

The page and its data work offline. Champion portraits use the saved Hell Hades image URL and need an internet connection; champions without a saved portrait show initials instead.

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
