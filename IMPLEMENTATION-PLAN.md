# rsl-tier - Implementation Plan for Codex / ChatGPT Terra Light

This plan is written so Codex can implement `rsl-tier` in small, verifiable steps without guessing. Give Codex one phase at a time, in order.

## Overview

**Project:** `rsl-tier`
**Goal:** CLI tier list viewer for Raid Shadow Legends, with data scraped from Hell Hades.
**Core question it answers:** For a given stage, which champions are strongest, and why.
**Default data dir:** `~/.config/rsl-tier`
**Language:** Python 3.10+
**Entry points:** `rsl-tier` command and `python -m rsl_tier`

## Scope

**In scope:**

- **Scraper:** Fetch one champion page by URL, parse basic info, ratings, skills, aura, gear.
- **Storage:** JSON files in config dir, with default path and override.
- **Config:** User can choose what to fetch and what to update.
- **CLI:** Interactive menu plus single commands for scrape, add, run, list, show, config.
- **Viewer logic:** Filter by stage, sort by tier and score, join champion to ratings.

**Out of scope:**

- **Web UI:** CLI only for v1.
- **Auto discovery:** No crawling of all champions in v1, only URLs the user adds.
- **Account features:** No login, no user tier lists, no favorites in v1.
- **Bypassing protections:** No CAPTCHA solving, no login scraping, no aggressive crawling.

## Tech Stack

| Layer | Choice | Reason |
| --- | --- | --- |
| **Language** | Python 3.10+ | Matches existing CLI work |
| **HTTP** | Requests | Simple, stable |
| **Parsing** | BeautifulSoup plus lxml | Tolerant of Hell Hades HTML changes |
| **CLI** | Argparse plus input prompts | No extra dependency for v1 |
| **Storage** | JSON files | Human readable, easy to debug |
| **Tests** | Pytest | Standard for CLI projects |
| **Packaging** | Setuptools, editable install | `pip install -e .` for dev |

## Architecture

```
rsl-tier/
  pyproject.toml
  README.md
  IMPLEMENTATION_PLAN.md
  rsl_tier/
    __init__.py
    __main__.py
    store.py
    config.py
    scraper.py
    cli.py
```

**Store:** Owns file paths, load, save, upsert. No scraping logic here.
**Config:** Owns fetch toggles, update mode, delay, user agent. No scraping logic here.
**Scraper:** Owns HTTP, HTML parsing, API calls. No CLI prompts here.
**CLI:** Owns prompts, commands, merging old and new data. No HTML parsing here.

Codex must keep these boundaries. If a file starts doing another layer job, split it.

## Data Model

### Characters file: `characters.json`

| Field | Type | Example |
| --- | --- | --- |
| **Id** | String, slug | `lydia-the-deathsiren` |
| **Name** | String | `Lydia the Deathsiren` |
| **Faction** | String | `Black Dwarf` |
| **Affinity** | String | `Void` |
| **Rarity** | String | `Legendary` |
| **Role** | String | `Support` |
| **Rating** | Number | `5` |
| **Tip** | String | `Top tier support who combines AoE Decrease DEF...` |
| **Aura** | String | `Increases Ally RES in Arena by 100` |
| **Skills** | List of objects | `Skill 1: Oppression...` |
| **Gear** | Object | `PVE stats, PVP stats, sets` |
| **Source url** | String | `https://hellhades.com/raid/champions/lydia-the-deathsiren/` |
| **Scraped at** | String, ISO date | `2026-12-19T21:00:00+05:30` |

### Stages file: `stages.json`

| Field | Type | Example |
| --- | --- | --- |
| **Id** | String, slug | `dungeons-spider` |
| **Name** | String | `Spider` |
| **Category** | String | `Dungeons` |
| **Display name** | String | `Dungeons: Spider` |

Stage ID must include group, because the same name appears in different groups. Examples: `dungeons-spider`, `hard-mode-spider`, `doom-tower-magma-dragon`, `core-areas-demon-lord`, `grim-forest-leshun`.

### Ratings file: `ratings.json`

| Field | Type | Example |
| --- | --- | --- |
| **Character id** | String | `lydia-the-deathsiren` |
| **Stage id** | String | `dungeons-spider` |
| **Stage name** | String | `Spider` |
| **Group** | String | `Dungeons` |
| **Score** | Number | `5` or `4.5` |
| **Source url** | String | Champion page URL |

### Jobs file: `scrape_jobs.json`

| Field | Type | Example |
| --- | --- | --- |
| **Id** | String, URL | Champion URL |
| **Url** | String | Champion URL |
| **Fetch** | Object | Per job fetch toggles |
| **Status** | String | `pending`, `done`, `error: ...` |
| **Created at** | String | ISO date |
| **Last run** | String | ISO date |

### Config file: `config.json`

```json
{
  "fetch": {
    "basic": true,
    "tip": true,
    "ratings": true,
    "arena_roles": true,
    "skills": true,
    "aura": true,
    "gear": true,
    "masteries": true,
    "blessings": true,
    "relics": false
  },
  "update_mode": "upsert",
  "delay_seconds": 1.0,
  "user_agent": "rsl-tier/0.1"
}
```

## CLI Spec

**Interactive menu, no args:**

```bash
rsl-tier
python -m rsl_tier
```

Menu options: `1. Scrape champion now`, `2. Add scrape job`, `3. Run all scrape jobs`, `4. Config what to fetch`, `5. List champions`, `6. Show champion`, `0. Exit`.

**Single commands:**

```bash
rsl-tier config
rsl-tier scrape https://hellhades.com/raid/champions/lydia-the-deathsiren/
rsl-tier scrape --interactive
rsl-tier add
rsl-tier run
rsl-tier list
rsl-tier show lydia-the-deathsiren
```

**Rules for CLI:**

- **Config command:** Prompt Y/n for each fetch key, save to config file.
- **Scrape command:** If URL missing, prompt for URL. If fetch override is requested, prompt per field, else use saved config.
- **Add command:** Prompt for URL, prompt for fetch override, save job with status pending.
- **Run command:** Loop saved jobs, scrape each, update status and last run, continue on error, do not stop whole run.
- **List command:** Print one line per champion: id, name, faction, affinity, source URL.
- **Show command:** Print champion JSON plus ratings sorted by score descending.
- **Update rule:** If a fetch key is false for this run, keep the old value in storage. Do not wipe it.

## Scraper Spec

**Input:** Full champion URL, for example `https://hellhades.com/raid/champions/lydia-the-deathsiren/`
**Output:** Dict with `character`, `stages`, `ratings`, `ids`.

**Steps Codex must implement:**

- **Step 1:** GET page HTML with configured User-Agent, timeout 20 seconds, raise on HTTP error.
- **Step 2:** Parse HTML with BeautifulSoup.
- **Step 3:** Extract IDs with regex from HTML: `/ratings/(\d+)`, `/meta/(\d+)`, `heroTypeId=(\d+)`, `/forms/(\d+)`. For Lydia, ratings ID is 773. Store all found IDs, do not fail if one is missing.
- **Step 4:** Parse basic info: H1 for name, search page text for Faction and Affinity labels.
- **Step 5:** Parse tip, aura, gear stats, skills only if fetch is enabled for that section.
- **Step 6:** Parse ratings groups: Core Areas, Grim Forest, Dungeons, Doom Tower, Hard Mode. For each group heading, find next table or list, parse name and score pairs. Example pairs: Demon Lord 5, Hydra 5, Spider 5, Fire Knight 4, Magma Dragon 4.5, Dreadhorn 2.5.
- **Step 7:** Call ratings API if ratings ID exists: `https://hellhades.com/wp-json/hh-api/v3/raid/ratings/{id}`. Log keys returned, do not crash on shape change. Use API as secondary source, HTML as primary for v1.
- **Step 8:** Other APIs to support later, not required for v1: blessings, meta, forms, auras. Log them as TODO, do not block scrape if they fail.
- **Step 9:** Sleep for `delay_seconds` after each scrape.
- **Step 10:** Return structured data, never raw HTML.

**Error rules:**

- **Missing section:** Log warning, continue, return empty list for that section.
- **HTTP error:** Raise, CLI catches and marks job as error.
- **Bad score:** Skip that row, do not crash whole scrape.
- **HTML change:** Parser must use heading text search, not fixed CSS positions.

## Implementation Phases for Codex

### Phase 0: Scaffolding

- **Task 0.1:** Create folder structure, `pyproject.toml` with `[build-system]`, `[project]`, `[project.scripts]`, `[tool.setuptools] packages = ["rsl_tier"]`.
- **Task 0.2:** Create empty `rsl_tier/__init__.py` with `__version__ = "0.1.0"`, plus `__main__.py` that calls `cli.main`.
- **Task 0.3:** Create `.gitignore` with `.venv/`, `__pycache__/`, `*.pyc`, `*.egg-info/`, `build/`, `dist/`.
- **Task 0.4:** Create venv, verify `pip install -e .` and `python -c "import rsl_tier"` work.
- **Acceptance:** `rsl-tier --help` runs, no ModuleNotFoundError.

### Phase 1: Storage

- **Task 1.1:** Implement `JsonStore` in `store.py` with default dir `Path.home() / ".config" / "rsl-tier"`, folder or file override, `load`, `save` with atomic temp write, `get_by_id`, `upsert`.
- **Task 1.2:** Implement `CharacterStore`, `StageStore`, `RatingStore`, `JobStore` with correct filenames.
- **Task 1.3:** Rating upsert key is `character_id` plus `stage_id`, not single `id`.
- **Acceptance:** Unit test creates store in temp dir, upserts same ID twice, file still has one entry with merged fields.

### Phase 2: Config

- **Task 2.1:** Implement `load_config`, `save_config`, `DEFAULT_CONFIG` in `config.py`.
- **Task 2.2:** Implement `prompt_yes_no` and `interactive_config` that asks Y/n per fetch key.
- **Task 2.3:** Merging rule: loaded config fills missing keys from defaults, never crashes on old config file.
- **Acceptance:** Deleting config file then running config recreates it with defaults.

### Phase 3: Scraper Core

- **Task 3.1:** Implement `slugify`, `fetch_html`, `extract_ids` in `scraper.py`.
- **Task 3.2:** Implement `parse_ratings_from_html` for the 5 groups listed above.
- **Task 3.3:** Implement `parse_basic`, `parse_tip`, `parse_aura`, `parse_gear`, `parse_skills` as separate functions.
- **Task 3.4:** Implement `scrape_champion(url, fetch)` that orchestrates all parsers and respects fetch toggles.
- **Acceptance:** With mocked HTML for Lydia, scraper returns 1 character, at least 20 ratings, stage IDs include group prefix.

### Phase 4: CLI

- **Task 4.1:** Implement `argparse` with subcommands `config`, `scrape`, `add`, `run`, `list`, `show`.
- **Task 4.2:** Implement `interactive_menu` loop with options 0 to 6.
- **Task 4.3:** Implement `do_scrape` with merge rule: disabled fetch keys keep old values.
- **Task 4.4:** Implement `do_add_job`, `do_run_jobs`, `do_list`, `do_show`.
- **Acceptance:** `rsl-tier scrape <lydia url>` saves to `~/.config/rsl-tier/characters.json` and `ratings.json`.

### Phase 5: Tier Viewer Logic

- **Task 5.1:** Implement `get_tier_list(stage_id)` that filters ratings by stage, joins to characters, sorts by score descending, then by name.
- **Task 5.2:** Implement `show` output that prints stage display name and score per rating.
- **Task 5.3:** Add tier label mapping: score 5 to S, 4.5 to A+, 4 to A, 3.5 to B, below 3 to C, for display only. Do not overwrite stored score.
- **Acceptance:** `rsl-tier show lydia-the-deathsiren` lists Dungeons Spider 5, Fire Knight 4, Doom Tower Dreadhorn 2.5 in sorted order.

### Phase 6: Polish, Tests, Docs

- **Task 6.1:** Add `tests/test_store.py`, `tests/test_config.py`, `tests/test_scraper.py` with mocked HTML and temp dirs. No live network in tests.
- **Task 6.2:** Add `README.md` with install, venv, run, and example Lydia flow.
- **Task 6.3:** Add logging: print warnings for missing sections, do not use tracebacks for user errors.
- **Task 6.4:** Verify `pip install -e .` from clean clone works on Windows PowerShell and Linux.
- **Acceptance:** `pytest` passes, `rsl-tier` menu works, README commands copy paste work.

## Testing Plan for Codex

- **Store tests:** Upsert same ID, load corrupt JSON returns empty list, save is atomic.
- **Config tests:** Missing file creates defaults, partial file merges defaults.
- **Scraper tests:** Use saved Lydia HTML snippet, assert name, faction, affinity, tip present, ratings count, stage ID uniqueness.
- **CLI tests:** Mock scraper, verify disabled fetch does not wipe old skills.
- **Manual test:** Scrape Lydia once, run `list` and `show`, verify files in config dir.

## Guardrails for Codex

- **Do not change:** Public CLI command names, JSON filenames, stage ID format, config keys, unless plan says so.
- **Do not add:** New dependencies without asking. Keep to requests, beautifulsoup4, lxml.
- **Do not scrape:** Login pages, CAPTCHA, private data. Respect `robots.txt` and delay.
- **Small diffs:** One phase per commit, one file per task where possible.
- **Ask if blocked:** If Hell Hades HTML shape is different from spec, log the new shape and stop, do not invent selectors.

## How to use this plan with Codex / Terra Light

Paste this prompt first, then one phase at a time:

```
Implement Phase 1 only from IMPLEMENTATION_PLAN.md.
Do not touch other phases.
Use only the files listed in that phase.
Show the diff and the test result when done.
```

After Phase 1 passes, repeat for Phase 2, then Phase 3, and so on. Do not ask Codex to do all phases in one run, Terra Light works best with one small, explicit phase per run.

## Setup - venv

```bash
python -m venv .venv
```

Activate:

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Linux:

```bash
source .venv/bin/activate
```

Install:

```bash
pip install -e .
```

## Run

```bash
rsl-tier
python -m rsl_tier
rsl-tier config
rsl-tier scrape https://hellhades.com/raid/champions/lydia-the-deathsiren/
rsl-tier list
rsl-tier show lydia-the-deathsiren
```
