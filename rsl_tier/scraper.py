import re
import time

import requests
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

OVERALL_RATING_SELECTOR = "#overall-rating .raid-rating span"
SUMMARY_SELECTOR = 'h2:has-text("Overview")'
AURA_SELECTOR = ".raid-aura-description"
GEAR_SELECTOR = 'h3:has-text("Recommended PVP Artifact Sets")'


def slugify(text):
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s or "unknown"


def fetch_html(url, user_agent):
    headers = {"User-Agent": user_agent}
    r = requests.get(url, headers=headers, timeout=20)
    r.raise_for_status()
    return r.text


def search_champion_image(name, user_agent):
    """Find a champion portrait from HellHades' search result tiles."""
    query = requests.utils.quote(name)
    try:
        html = fetch_html(f"https://hellhades.com/?s={query}", user_agent)
    except requests.RequestException:
        return ""
    soup = BeautifulSoup(html, "html.parser")
    wanted = slugify(name)
    tiles = soup.select("ul.hh-search__tiles a.hh-search__tile")
    for tile in tiles:
        title = tile.select_one(".hh-search__tile-name")
        href = tile.get("href", "")
        candidate = slugify(title.get_text(" ", strip=True)) if title else slugify(href.rstrip("/").rsplit("/", 1)[-1])
        if candidate != wanted and wanted not in candidate and candidate not in wanted:
            continue
        image = tile.select_one(".hh-search__tile-art img")
        if image:
            url = image.get("src") or image.get("data-orig-src") or image.get("data-src")
            if url and url.startswith("https://"):
                return url
    return ""


def fetch_rendered_html(url, user_agent, wait_selector=OVERALL_RATING_SELECTOR):
    """Return rendered page HTML after the requested selector is visible."""
    with sync_playwright() as playwright:
        try:
            browser = playwright.chromium.launch()
        except Exception as error:
            if "executable doesn't exist" in str(error).casefold():
                raise RuntimeError(
                    "Playwright Chromium is not installed. Run "
                    "'python -m playwright install chromium'."
                ) from error
            raise
        try:
            context = browser.new_context(user_agent=user_agent)
            try:
                page = context.new_page()
                page.goto(url, wait_until="domcontentloaded", timeout=20_000)
                page.locator(wait_selector).wait_for(
                    state="visible", timeout=15_000
                )
                # HellHades fills champion panels independently. Wait briefly for
                # each requested panel before taking the rendered snapshot.
                for selector in wait_selector.split(","):
                    try:
                        page.locator(selector.strip()).first.wait_for(
                            state="visible", timeout=3_000
                        )
                    except Exception:
                        pass
                page.wait_for_timeout(1_000)
                return page.content()
            finally:
                context.close()
        finally:
            browser.close()


def extract_ids(html):
    ids = {}
    m = re.search(r"/ratings/(\d+)", html)
    if m:
        ids["ratings_id"] = m.group(1)
    m = re.search(r"/meta/(\d+)", html)
    if m:
        ids["meta_id"] = m.group(1)
    m = re.search(r"heroTypeId=(\d+)", html)
    if m:
        ids["hero_type_id"] = m.group(1)
    m = re.search(r"/forms/(\d+)", html)
    if m:
        ids["form_id"] = m.group(1)
    return ids


def find_text_after(soup, needle):
    tag = soup.find(string=re.compile(needle, re.IGNORECASE))
    if not tag:
        return ""
    parent = tag.parent
    nxt = parent.find_next(["p", "div", "span", "li"])
    return nxt.get_text(" ", strip=True) if nxt else ""


def parse_overview(soup):
    """Extract overview copy only from the champion's Overview section."""
    heading = next(
        (
            item for item in soup.find_all(["h2", "h3", "h4"])
            if re.search(r"\boverview\b", item.get_text(" ", strip=True), re.IGNORECASE)
        ),
        None,
    )
    if not heading:
        return ""
    section = heading.find_parent(class_=re.compile(r"\bfusion-layout-column\b"))
    if not section:
        section = heading.find_parent(class_=re.compile(r"\bfusion-column-wrapper\b"))
    if not section:
        return ""

    parts = []
    alert = section.select_one(".fusion-alert-content-wrapper .fusion-alert-content")
    if alert:
        text = re.sub(r"\s+([,.;:!?])", r"\1", alert.get_text(" ", strip=True))
        if text:
            parts.append(text)
    for paragraph in section.find_all("p"):
        text = re.sub(r"\s+([,.;:!?])", r"\1", paragraph.get_text(" ", strip=True))
        if text and text not in parts:
            parts.append(text)
    return "\n\n".join(parts)


def parse_gear(soup):
    """Read each gear recommendation from its heading and adjacent content."""
    labels = {
        "recommended pve stats": "pve_stats",
        "recommended pve artifact sets": "pve_sets",
        "recommended pvp stats": "pvp_stats",
        "recommended pvp artifact sets": "pvp_sets",
    }
    gear = {}
    for heading in soup.find_all(["h2", "h3", "h4"]):
        label = " ".join(heading.get_text(" ", strip=True).split()).casefold()
        key = labels.get(label)
        if not key:
            continue
        title = heading.find_parent(class_=re.compile(r"\bfusion-title\b"))
        if not title:
            continue
        content = title.find_next_sibling(
            "div", class_=re.compile(r"\bfusion-text\b")
        )
        if content:
            value = content.get_text(" ", strip=True)
            if value:
                gear[key] = value
    return gear


def parse_ratings_from_html(soup):
    # Current Hell Hades markup groups each stage under a section heading and
    # represents its score with full or half-star icons.
    content_sections = soup.select(".raid-ratings-content")
    content_ratings = []
    for section in content_sections:
        heading = section.find("h3")
        group = heading.get_text(" ", strip=True) if heading else ""
        if not group:
            continue
        for row in section.select(".raid-ratings-list .raid-rating"):
            label = row.select_one(".raid-rating-label")
            stars = row.select_one(".star-ratings")
            # Rows with .raid-meta-value are counts or other metadata, not stars.
            if not label or not stars:
                continue
            stage_name = label.get_text(" ", strip=True).rstrip(":").strip()
            if not stage_name:
                continue

            score = 0.0
            has_star = False
            for star in stars.find_all("i"):
                classes = set(star.get("class", []))
                if "fa-star-half" in classes or "fa-star-half-alt" in classes:
                    score += 0.5
                    has_star = True
                elif "fa-star" in classes:
                    score += 1.0
                    has_star = True
            if has_star and score <= 5:
                content_ratings.append(
                    {"group": group, "stage_name": stage_name, "score": score}
                )

    if content_ratings:
        return content_ratings

    # Older Hell Hades markup used tables or lists beneath group headings.
    # Hell Hades groups ratings under headings like Core Areas, Dungeons, Doom Tower, Hard Mode, Grim Forest
    groups = ["Core Areas", "Grim Forest",
              "Dungeons", "Doom Tower", "Hard Mode"]
    out = []
    for h in soup.find_all(["h2", "h3", "h4"]):
        title = h.get_text(" ", strip=True)
        group = None
        for g in groups:
            if g.lower() in title.lower():
                group = g
        if not group:
            continue
        # Look for the next table or list after this heading
        nxt = h.find_next(["table", "ul", "ol"])
        if not nxt:
            continue
        if nxt.name == "table":
            for row in nxt.find_all("tr"):
                cells = [c.get_text(" ", strip=True)
                         for c in row.find_all(["td", "th"])]
                if len(cells) >= 2:
                    try:
                        score = float(cells[1])
                    except ValueError:
                        continue
                    out.append(
                        {"group": group, "stage_name": cells[0], "score": score})
        else:
            for li in nxt.find_all("li"):
                text = li.get_text(" ", strip=True)
                if ":" in text:
                    name, val = text.rsplit(":", 1)
                    try:
                        out.append(
                            {"group": group, "stage_name": name.strip(), "score": float(val.strip())})
                    except ValueError:
                        pass
    return out


def parse_star_score(container):
    """Count full and half-star icons inside a rating container."""
    score = 0.0
    has_star = False
    for star in container.select("i"):
        classes = star.get("class", [])
        if not isinstance(classes, (list, tuple, set)):
            classes = str(classes).split()
        classes = set(classes)
        if "fa-star-half" in classes or "fa-star-half-alt" in classes:
            score += 0.5
            has_star = True
        elif "fa-star" in classes:
            score += 1.0
            has_star = True
    return score if has_star and score <= 5 else None


def parse_arena_roles(soup):
    roles = []
    for container in soup.select("#roles .arena-class-container"):
        stars = container.select_one(".star-ratings")
        score = parse_star_score(stars) if stars else None
        if score is None:
            continue
        for image in container.select("img[alt], img[title]"):
            label = image.get("alt", "") or image.get("title", "")
            if isinstance(label, list):
                label = " ".join(label)
            if not isinstance(label, str):
                continue
            label = label.strip()
            if not label or label.casefold() == "undefined":
                continue
            roles.append({"name": label, "score": score})
    return roles


def parse_live_arena(soup):
    stats = soup.select_one("#stats .optimiser-data-stats")
    if not stats:
        return None

    selected_rank = soup.select_one("#stats #optimiserRank option[selected]")
    rank = selected_rank.get_text(" ", strip=True) if selected_rank else ""
    result = {"rank": rank}
    for row in stats.find_all("div", recursive=False):
        match = re.search(
            r"([^:]+):\s*([0-9]+(?:\.[0-9]+)?)\s*%",
            row.get_text(" ", strip=True),
        )
        if match:
            key = match.group(1).strip().lower().replace(" ", "_")
            result[f"{key}_percent"] = float(match.group(2))
    return result if len(result) > 1 else None


def parse_masteries(soup):
    masteries = {}
    for container in soup.select(".msb-container[id]"):
        container_id = container.get("id")
        if not isinstance(container_id, str) or not container_id:
            continue
        trees = {}
        for tree in ("offense", "defense", "support"):
            selected = []
            for mastery in container.select(f".msb-{tree} .msb-mastery-image"):
                classes = mastery.get("class", [])
                if "rslm-disabled" in classes:
                    continue
                image = mastery.select_one("img[title]")
                title = image.get("title", "") if image else ""
                if isinstance(title, str) and title.strip():
                    selected.append(title.strip())
            if selected:
                trees[tree] = selected
        if trees:
            masteries[container_id] = trees
    return masteries


def parse_blessings(soup):
    blessings = []
    for card in soup.select(".raid-blessing-container .raid-blessing"):
        heading = card.find("h3")
        image = card.select_one("img.blessing_icon[alt]")
        name = image.get("alt", "") if image else ""
        if not isinstance(name, str):
            name = ""
        name = re.sub(r"\s+blessing\s*$", "", name,
                      flags=re.IGNORECASE).strip()
        rank = heading.get_text(" ", strip=True) if heading else ""
        if name or rank:
            blessings.append({"rank": rank, "name": name})
    return blessings


def parse_relics(soup):
    relics = []
    for card in soup.select(".raid-relics-container .raid-relic"):
        title = card.select_one(".raid-relic-title")
        name = title.get_text(" ", strip=True) if title else ""
        if not name:
            continue
        gemstones = []
        for item in card.select(".raid-relic-gemstone[title]"):
            gemstone = item.get("title", "")
            if isinstance(gemstone, list):
                gemstone = " ".join(gemstone)
            if isinstance(gemstone, str) and gemstone.strip():
                gemstones.append(gemstone.strip())
        sources = []
        for image in card.select(".relic-source-img[title]"):
            source = image.get("title", "")
            if isinstance(source, str) and source.strip() and source not in sources:
                sources.append(source.strip())
        relics.append(
            {"name": name, "gemstones": gemstones, "sources": sources})
    return relics


def parse_skills(soup):
    skills = []
    for card in soup.select("#raid-skills .raid-skill"):
        # HellHades currently renders skill names in h3 elements; older pages
        # used h4. Accept either heading so syncs keep capturing skills as the
        # site markup changes.
        title = card.select_one(".raid-skill-title-row h3, .raid-skill-title-row h4")
        description = card.select_one(".raid-skill-description")
        if not title or not description:
            continue
        name = title.get_text(" ", strip=True)
        text = " ".join(description.get_text(" ", strip=True).split())
        if not name or not text:
            continue
        cooldown = card.select_one(".raid-skill-cooldown")
        effects = []
        for image in card.select(".raid-skill-icons img[alt], .raid-skill-icons img[title]"):
            effect = (image.get("alt") or image.get("title") or "").strip()
            if effect and effect.casefold() != "undefined" and effect not in effects:
                effects.append(effect)
        books = [
            " ".join(row.get_text(" ", strip=True).split())
            for row in card.select(".raid-skill-book-row")
            if row.get_text(" ", strip=True)
        ]
        multipliers = [
            " ".join(item.get_text(" ", strip=True).split())
            for item in card.select(".raid-skill-multipliers > div")
            if item.get_text(" ", strip=True)
        ]
        skill = {"name": name, "description": text}
        if cooldown:
            skill["cooldown"] = " ".join(cooldown.get_text(" ", strip=True).split())
        if effects:
            skill["effects"] = effects
        if books:
            skill["books"] = books
        if multipliers:
            skill["multipliers"] = multipliers
        skills.append(skill)
    return skills


def skill_text(skills):
    lines = []
    for skill in skills:
        line = f"{skill['name']}: {skill['description']}"
        if skill.get("cooldown"):
            line += f" ({skill['cooldown']})"
        if skill.get("books"):
            line += " | Books: " + "; ".join(skill["books"])
        if skill.get("multipliers"):
            line += " | " + "; ".join(skill["multipliers"])
        lines.append(line)
    return lines


def parse_ratings_api(ratings_id, user_agent):
    if not ratings_id:
        return []
    url = f"https://hellhades.com/wp-json/hh-api/v3/raid/ratings/{ratings_id}"
    try:
        r = requests.get(url, headers={"User-Agent": user_agent}, timeout=20)
        r.raise_for_status()
        data = r.json()
    except Exception as e:
        print(f"Ratings API failed: {e}")
        return []
    # API shape can change, handle dict or list generically
    print(
        f"Ratings API keys: {list(data.keys()) if isinstance(data, dict) else type(data)}")
    return []


def _scrape_champion(url, fetch):
    progress = fetch.get("_progress")
    if progress:
        progress("Fetching champion page")
    cfg_agent = fetch.get("_user_agent", "rsl-tier/0.1")
    html = fetch_html(url, cfg_agent)
    soup = BeautifulSoup(html, "html.parser")
    fetch_method = "static"
    rating_missing = soup.select_one(OVERALL_RATING_SELECTOR) is None
    summary_missing = fetch.get("summary") and not parse_overview(soup)
    optional_sections = (
        ("ratings", ".raid-ratings-content .raid-rating-label"),
        ("aura", AURA_SELECTOR),
        ("arena_roles", "#roles .arena-class-container"),
        ("live_arena", "#stats .optimiser-data-stats"),
        ("masteries", ".msb-container[id]"),
        ("blessings", ".raid-blessing-container .raid-blessing"),
        ("relics", ".raid-relics-container .raid-relic"),
        ("skills", "#raid-skills .raid-skill"),
    )
    missing_sections = [
        key for key, selector in optional_sections
        if fetch.get(key) and soup.select_one(selector) is None
    ]
    parsed_gear = parse_gear(soup) if fetch.get("gear") else {}
    gear_missing = fetch.get("gear") and not {
        "pve_sets", "pvp_sets"
    }.issubset(parsed_gear)
    if rating_missing or summary_missing or missing_sections or gear_missing:
        try:
            if progress:
                progress("Loading rendered sections")
            wait_selector = OVERALL_RATING_SELECTOR
            if not rating_missing:
                if summary_missing:
                    wait_selector = SUMMARY_SELECTOR
                elif missing_sections:
                    wait_selector = ", ".join(
                        selector for key, selector in optional_sections
                        if key in missing_sections
                    )
                elif gear_missing:
                    wait_selector = GEAR_SELECTOR
            html = fetch_rendered_html(url, cfg_agent, wait_selector)
            soup = BeautifulSoup(html, "html.parser")
            fetch_method = "rendered"
        except Exception as error:
            print(
                f"Warning: rendered page fetch failed; continuing with static HTML: {error}")
        if soup.select_one(OVERALL_RATING_SELECTOR) is None:
            print("Warning: overall rating was not found in static or rendered HTML.")
        if fetch.get("summary") and not parse_overview(soup):
            print("Warning: champion summary was not found in static or rendered HTML.")
        for key, selector in optional_sections:
            if fetch.get(key) and soup.select_one(selector) is None:
                print(
                    f"Warning: {key.replace('_', ' ')} section was not found in static or rendered HTML.")
        if fetch.get("gear"):
            parsed_gear = parse_gear(soup)
            missing_sets = {"pve_sets", "pvp_sets"} - set(parsed_gear)
            if missing_sets:
                print("Warning: recommended artifact sets were not found in static or rendered HTML.")
    ids = extract_ids(html)

    if progress:
        progress("Extracting champion data")

    h1 = soup.find("h1")
    name = h1.get_text(" ", strip=True) if h1 else slugify(url)
    char_id = slugify(name)

    character = {"id": char_id, "name": name,
                 "source_url": url, "scrape_ids": ids}
    stages = []
    ratings = []

    if fetch.get("basic"):
        image_url = search_champion_image(name, cfg_agent)
        if image_url:
            character["image_url"] = image_url
        image_meta = soup.find("meta", attrs={"property": "og:image"})
        fallback_image_url = image_meta.get("content", "") if image_meta else ""
        if not image_url and isinstance(fallback_image_url, str) and fallback_image_url.strip():
            image_url = fallback_image_url
            character["image_url"] = image_url.strip()

        faction_icon = None
        affinity_icon = None
        for icon in soup.select(".raid-affinity-icon img.affinity-icon[alt]"):
            alt_value = icon.get("alt", "")
            if isinstance(alt_value, list):
                alt_value = " ".join(alt_value)
            if not isinstance(alt_value, str):
                continue
            alt = alt_value.strip()
            if re.search(r"\s+faction\s*$", alt, re.IGNORECASE):
                faction_icon = re.sub(
                    r"\s+faction\s*$", "", alt, flags=re.IGNORECASE).strip()
            elif re.search(r"\s+affinity\s*$", alt, re.IGNORECASE):
                affinity_icon = re.sub(
                    r"\s+affinity\s*$", "", alt, flags=re.IGNORECASE).strip()

        if faction_icon:
            character["faction"] = faction_icon
        else:
            faction = find_text_after(soup, "Faction")
            if faction:
                character["faction"] = re.sub(
                    r"\s+faction\s*$", "", faction, flags=re.IGNORECASE
                ).strip()
        if affinity_icon:
            character["affinity"] = affinity_icon

    # The overall champion rating is separate from the basic-info fields and
    # should be captured even when the user disables the basic fetch section.
    overall_rating = soup.select_one(OVERALL_RATING_SELECTOR)
    if overall_rating:
        try:
            character["overall_rating"] = float(
                overall_rating.get_text(strip=True))
        except ValueError:
            pass

    if fetch.get("summary"):
        summary = parse_overview(soup)
        if summary:
            character["summary"] = summary

    if fetch.get("arena_roles"):
        arena_roles = parse_arena_roles(soup)
        if arena_roles:
            character["arena_roles"] = arena_roles

    if fetch.get("live_arena"):
        live_arena = parse_live_arena(soup)
        if live_arena:
            character["live_arena"] = live_arena

    if fetch.get("masteries"):
        masteries = parse_masteries(soup)
        if masteries:
            character["masteries"] = masteries

    if fetch.get("blessings"):
        blessings = parse_blessings(soup)
        if blessings:
            character["blessings"] = blessings

    if fetch.get("relics"):
        relics = parse_relics(soup)
        if relics:
            character["relics"] = relics

    if fetch.get("aura"):
        aura = soup.select_one(AURA_SELECTOR)
        if aura:
            text = aura.get_text(" ", strip=True)
            if text:
                character["aura"] = text

    if fetch.get("gear"):
        gear = parse_gear(soup)
        if gear:
            character["gear"] = gear

    if fetch.get("skills"):
        skills = parse_skills(soup)
        if skills:
            character["skills"] = skills
            character["skills_text"] = skill_text(skills)

    if fetch.get("ratings"):
        parsed = parse_ratings_from_html(soup)
        parse_ratings_api(ids.get("ratings_id"), cfg_agent)
        for item in parsed:
            # Disambiguate same dungeon name in different groups
            stage_id = slugify(f"{item['group']}-{item['stage_name']}")
            stages.append({"id": stage_id, "name": item["stage_name"], "category": item["group"],
                          "display_name": f"{item['group']}: {item['stage_name']}"})
            ratings.append({"character_id": char_id, "stage_id": stage_id,
                           "stage_name": item["stage_name"], "group": item["group"], "score": item["score"], "source_url": url})

    return {"character": character, "stages": stages, "ratings": ratings,
            "ids": ids, "fetch_method": fetch_method}


def scrape_champion(url, fetch):
    """Scrape one champion and honor the configured delay even on failure."""
    try:
        return _scrape_champion(url, fetch)
    finally:
        time.sleep(fetch.get("_delay", 1.0))
