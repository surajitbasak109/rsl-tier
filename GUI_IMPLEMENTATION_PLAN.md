# GUI implementation plan: standalone HTML champion viewer

This plan builds a local, interactive champion viewer from the data already stored by `rsl-tier`. It is organized so you can learn each piece and implement it one phase at a time.

## Goal

Add a `rsl-tier gui` command that generates a polished, self-contained HTML file from the saved character, stage, and rating JSON data, then opens it in the user's browser. The page works offline and needs no running web server or new package dependency.

The generated page is a snapshot. Run `rsl-tier gui` again after scraping or syncing to refresh it.

## Product outline

### Champion browser

- Dark, high-contrast theme with a restrained gold accent and faction/affinity badges.
- Responsive champion cards with name, portrait when available, faction, affinity, and overall rating.
- Search by champion name.
- Filter by faction and affinity.
- Sort by overall rating, name, and rating count.
- Display a clear empty state when there are no saved champions or no matching results.

### Champion details

Selecting a card opens a detail panel or modal with the saved champion information:

- Summary and overall rating.
- Ratings grouped by content area, with stage labels and scores.
- Arena roles and Live Arena rates when saved.
- Aura, skills, and gear when saved.
- Masteries, blessings, and relics when saved.

The list remains compact; detail sections appear only when the selected champion has data for them.

## Design and data decisions

- Read records through `CharacterStore`, `RatingStore`, and `StageStore`; do not read config files directly in the page generator.
- Join ratings to characters by `character_id`, and stage names through `stage_id`.
- Use the saved `overall_rating` for the champion card. Keep content-specific scores separate and show them under their groups.
- Add an `image_url` character field from the page's `og:image` metadata in a later data phase. Until then, cards use an initials placeholder when no portrait URL is saved.
- Generate one HTML document containing its CSS, JavaScript, and data snapshot. The browser must not fetch the local JSON files, since browsers restrict local-file access.
- Escape data before embedding it in HTML or JavaScript. Prefer DOM `textContent` for champion text, and escape `<` in embedded JSON so a name or summary cannot terminate a `<script>` element.
- Use no external fonts, scripts, stylesheets, analytics, or image services. If a stored `image_url` points to Hell Hades, explain that portraits need an internet connection while the rest of the viewer works offline.
- Keep the viewer read-only. Scraping, editing, and deleting records remain CLI responsibilities.

## How to use this plan

Implement one phase at a time. After each phase, inspect the changed files and try the checkpoint before continuing.

Suggested prompt:

```text
Implement Phase 1 only from GUI_IMPLEMENTATION_PLAN.md.
Explain what I should learn from each change.
Do not implement later phases.
Show the diff and how I can verify the checkpoint.
```

## Phase 0: Map the data the GUI can display

**Learn:** How the app's normalized data is stored across multiple JSON files.

1. Inspect the record fields in `characters.json`, `ratings.json`, and `stages.json`.
2. Write down the join path: rating `character_id` to character `id`, and rating `stage_id` to stage `id`.
3. Identify optional fields and decide how the GUI should look when they are absent.
4. Keep overall champion ratings separate from stage-specific ratings.

**Checkpoint:** A small example mapping shows one champion, its overall rating, and its stage scores with display names.

## Phase 1: Generate a minimal HTML file

**Learn:** HTML structure, CSS, and safe data embedding.

1. Add `rsl_tier/gui.py` with a function that accepts prepared champion data and returns an HTML string.
2. Start with a header, one champion card, and a detail panel using a small in-memory example.
3. Add the page's CSS inside a `<style>` element and JavaScript inside a `<script>` element.
4. Embed data as JSON and escape `<` as `\\u003c`; build visible user-provided text with DOM `textContent`, not string-built `innerHTML`.
5. Write the generated page to a temporary file and open it with Python's `webbrowser` module.

**Checkpoint:** Opening the generated file shows the sample champion without a server or network access.

## Phase 2: Build the visual layout

**Learn:** Responsive CSS and component-based page structure.

1. Create the dark champion collection layout with a title bar, count, search box, filters, and responsive card grid.
2. Add a clear rating badge, faction and affinity labels, and portrait or initials placeholder.
3. Build a detail panel that separates overview, content ratings, and build recommendations.
4. Make the layout usable on narrow screens and by keyboard; use semantic buttons, labels, and visible focus styles.
5. Keep colors and icons decorative; include text labels so ratings and factions remain understandable without color.

**Checkpoint:** The static sample page is readable on desktop and a narrow/mobile viewport.

## Phase 3: Add browser interactions

**Learn:** DOM events, filtering, sorting, and rendering from data.

1. Render all champion cards from the embedded snapshot.
2. Add name search, faction filter, and affinity filter.
3. Add sorting by overall rating descending and champion name.
4. Open the detail panel when a card is selected; close it with a button, Escape, or clicking its close control.
5. Add empty states and preserve keyboard focus when opening and closing the detail view.

**Checkpoint:** Search, filters, sort, and detail view work with several in-memory champions, including champions with missing optional fields.

## Phase 4: Connect real stored data

**Learn:** Preparing a view model from normalized records.

1. Load characters, ratings, and stages with the existing Store classes.
2. Join records into a UI view model without changing the stored JSON schema.
3. Group ratings under their stage category and display name.
4. Pass optional fields through without inventing values. Missing overall ratings display as `N/A`; missing detail sections are omitted.
5. Add `image_url` extraction from `og:image` metadata in the scraper and show a local initials placeholder if no image exists.

**Checkpoint:** The generated page shows saved champions and their content ratings, and does not crash on an empty or partially populated store.

## Phase 5: Add the CLI command

**Learn:** Connecting a presentation feature to argparse without mixing it into scraping.

1. Add the `gui` subcommand to `rsl_tier/cli.py`.
2. Support `--output PATH` to choose where to write the HTML; default to `~/.config/rsl-tier/tier-list.html`.
3. Support `--no-open` for users who only want to generate the file.
4. Print the output path after generation and open it with `webbrowser.open()` unless `--no-open` was supplied.
5. Handle no champions with a useful empty page or a clear message, without a traceback.

**Checkpoint:** `rsl-tier gui` generates and opens the page; `rsl-tier gui --no-open` generates it without launching a browser; a custom `--output` path is respected.

## Phase 6: Local checks and documentation

**Learn:** Testing generated interfaces and documenting a repeatable workflow.

1. Add standard-library `unittest` checks for view-model joins, HTML generation, safe JSON embedding, missing data, and output paths. No live network is needed.
2. Check the generated document contains no external JavaScript or CSS dependencies.
3. Verify existing CLI commands still work: `scrape`, `sync`, `list`, and `show`.
4. Document GUI generation, refresh behavior, and the offline/portrait limitation in `README.md`.
5. Do not add a server, account system, data editing, or publishing as part of this plan.

**Checkpoint:** Local checks pass, and the documented PowerShell commands work in the project virtual environment.

## Likely files changed

- `rsl_tier/gui.py`: view-model preparation and HTML generation.
- `rsl_tier/cli.py`: `gui` command and output options.
- `rsl_tier/scraper.py`: optional portrait URL extraction.
- `README.md`: installation-free GUI usage and refresh instructions.
- `tests/test_gui.py`: local generated-page checks.

Do not begin implementation until you choose a phase. Keep the existing CLI and stored stage IDs working as they do now.
