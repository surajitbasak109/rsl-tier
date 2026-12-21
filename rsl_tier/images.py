"""Download champion portraits from HellHades search results."""

import json
import re
from pathlib import Path
from urllib.parse import quote, urlparse

import requests
from bs4 import BeautifulSoup
from playwright.sync_api import sync_playwright

from .store import DEFAULT_DIR, ChampionFileStore

IMAGE_DIR = DEFAULT_DIR.parent / "assets" / "images"
USER_AGENT = "rsl-tier/0.1"
MIME_EXTENSIONS = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "image/gif": ".gif",
}


def _find_image_url(html, query):
    soup = BeautifulSoup(html, "html.parser")
    wanted = re.sub(r"[^a-z0-9]+", "-", query.casefold()).strip("-")
    tiles = soup.select("ul.hh-search__tiles a.hh-search__tile")
    for tile in tiles:
        title = tile.select_one(".hh-search__tile-name")
        href = tile.get("href", "")
        label = title.get_text(" ", strip=True) if title else urlparse(href).path.rstrip("/").split("/")[-1]
        candidate = re.sub(r"[^a-z0-9]+", "-", label.casefold()).strip("-")
        if candidate != wanted and wanted not in candidate:
            continue
        image = tile.select_one(".hh-search__tile-art img")
        if image:
            image_url = image.get("data-orig-src") or image.get("src") or image.get("data-src")
            if image_url and image_url.startswith("https://"):
                return image_url
    return ""


def search_image_url(query, user_agent=USER_AGENT, page=None):
    search_url = f"https://hellhades.com/?s={quote(query)}"
    if page is not None:
        try:
            page.goto(search_url, wait_until="domcontentloaded", timeout=30_000)
            try:
                page.locator("ul.hh-search__tiles a.hh-search__tile").first.wait_for(
                    state="attached", timeout=5_000
                )
            except Exception:
                # Search content can arrive late or remain in the DOM but hidden.
                page.wait_for_timeout(1_000)
            image_url = _find_image_url(page.content(), query)
            if image_url:
                return image_url
        except Exception:
            pass

    try:
        response = requests.get(search_url, headers={"User-Agent": user_agent}, timeout=20)
        response.raise_for_status()
        return _find_image_url(response.text, query)
    except requests.RequestException:
        return ""


def download_image(image_url, stem, directory=IMAGE_DIR):
    response = requests.get(image_url, headers={"User-Agent": USER_AGENT}, timeout=30)
    response.raise_for_status()
    content_type = response.headers.get("Content-Type", "").split(";", 1)[0].lower()
    extension = MIME_EXTENSIONS.get(content_type)
    if not extension:
        extension = Path(urlparse(image_url).path).suffix.lower()
    if extension not in set(MIME_EXTENSIONS.values()):
        raise ValueError(f"Unsupported image type: {content_type or extension or 'unknown'}")
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / f"{stem}{extension}"
    target.write_bytes(response.content)
    return target


def sync_character_images(data_dir=DEFAULT_DIR, image_dir=IMAGE_DIR):
    data_dir = Path(data_dir)
    image_dir = Path(image_dir)
    manifest_path = data_dir / "champions.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    characters_path = data_dir / "characters.json"
    try:
        characters = json.loads(characters_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        characters = []
    updated = succeeded = failed = 0
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        try:
            page = browser.new_page(user_agent=USER_AGENT)
            for entry in manifest:
                filename = entry.get("file")
                if not filename:
                    continue
                relative_path = Path(filename)
                if relative_path.is_absolute() or ".." in relative_path.parts:
                    print(f"Skipped unsafe manifest path: {filename}")
                    continue
                character_path = data_dir / relative_path
                try:
                    character = json.loads(character_path.read_text(encoding="utf-8"))
                    query = character_path.stem
                    existing_url = character.get("image_url", "")
                    existing_name = Path(urlparse(existing_url).path).name
                    if existing_url.startswith("/assets/images/") and (image_dir / existing_name).is_file():
                        succeeded += 1
                        print(f"Already saved {character.get('name', query)} portrait: {existing_url}")
                        continue
                    remote_url = search_image_url(query, page=page)
                    if not remote_url:
                        raise ValueError("No matching HellHades search image found")
                    target = download_image(remote_url, query, image_dir)
                    relative_url = f"/assets/images/{target.name}"
                    character["image_url"] = relative_url
                    ChampionFileStore._write_json(character_path, character)
                    for item in characters:
                        if item.get("id") == character.get("id"):
                            item["image_url"] = relative_url
                            updated += 1
                            break
                    succeeded += 1
                    print(f"Saved {character.get('name', query)} portrait: {relative_url}")
                except Exception as error:
                    failed += 1
                    print(f"Failed {filename}: {error}")
        finally:
            browser.close()

    if characters:
        ChampionFileStore._write_json(characters_path, characters)
    print(f"Image sync complete: {succeeded} downloaded, {failed} failed, {updated} central records updated.")
