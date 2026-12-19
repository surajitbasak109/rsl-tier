import re
import time
import requests
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

OVERALL_RATING_SELECTOR = "#overall-rating .raid-rating span"
SUMMARY_SELECTOR = ".fusion-alert-content-wrapper .fusion-alert-content"


def slugify(text):
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s or "unknown"


def fetch_html(url, user_agent):
    headers = {"User-Agent": user_agent}
    r = requests.get(url, headers=headers, timeout=20)
    r.raise_for_status()
    return r.text


def fetch_rendered_html(url, user_agent):
    """Return browser-rendered HTML after the champion rating is visible."""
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
                page.locator(OVERALL_RATING_SELECTOR).wait_for(
                    state="visible", timeout=15_000
                )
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
    cfg_agent = fetch.get("_user_agent", "rsl-tier/0.1")
    html = fetch_html(url, cfg_agent)
    soup = BeautifulSoup(html, "html.parser")
    fetch_method = "static"
    rating_missing = soup.select_one(OVERALL_RATING_SELECTOR) is None
    summary_missing = fetch.get("summary") and soup.select_one(SUMMARY_SELECTOR) is None
    if rating_missing or summary_missing:
        try:
            html = fetch_rendered_html(url, cfg_agent)
            soup = BeautifulSoup(html, "html.parser")
            fetch_method = "rendered"
        except Exception as error:
            print(
                f"Warning: rendered page fetch failed; continuing with static HTML: {error}")
        if soup.select_one(OVERALL_RATING_SELECTOR) is None:
            print("Warning: overall rating was not found in static or rendered HTML.")
        if fetch.get("summary") and soup.select_one(SUMMARY_SELECTOR) is None:
            print("Warning: champion summary was not found in static or rendered HTML.")
    ids = extract_ids(html)

    h1 = soup.find("h1")
    name = h1.get_text(" ", strip=True) if h1 else slugify(url)
    char_id = slugify(name)

    character = {"id": char_id, "name": name,
                 "source_url": url, "scrape_ids": ids}
    stages = []
    ratings = []

    if fetch.get("basic"):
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
        summary = soup.select_one(SUMMARY_SELECTOR)
        if summary:
            text = summary.get_text(" ", strip=True)
            if text:
                character["summary"] = text

    if fetch.get("tip"):
        tip = find_text_after(soup, r"Tip")
        if tip:
            character["tip"] = tip

    if fetch.get("aura"):
        aura = find_text_after(soup, r"Aura")
        if aura:
            character["aura"] = aura

    if fetch.get("gear"):
        pve_stats = find_text_after(soup, r"Recommended PVE Stats")
        pvp_stats = find_text_after(soup, r"Recommended PVP Stats")
        character["gear"] = {"pve_stats": pve_stats, "pvp_stats": pvp_stats}

    if fetch.get("skills"):
        skills = []
        for tag in soup.find_all(string=re.compile(r"Skill \d+:", re.IGNORECASE)):
            skills.append(tag.strip())
        if skills:
            character["skills_text"] = skills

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
