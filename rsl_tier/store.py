import json
import re
import tempfile
import time
from pathlib import Path

CONFIG_DIR = Path.home() / ".config" / "rsl-tier"
DEFAULT_DIR = Path(__file__).resolve().parent.parent / "frontend" / "public" / "data"


def _replace_with_retry(temporary_path, destination):
    """Replace a data file, with a Windows-compatible lock fallback."""
    for attempt in range(10):
        try:
            temporary_path.replace(destination)
            return
        except PermissionError:
            if attempt < 9:
                time.sleep(0.1 * (attempt + 1))
    # Some Windows readers deny replace/delete sharing even after retries.
    # Keep the fully written temp file as the source and update the destination.
    destination.write_text(temporary_path.read_text(encoding="utf-8"), encoding="utf-8")


class JsonStore:
    def __init__(self, path=None, filename="store.json", migrate_legacy=False):
        using_default = path is None
        if path is None:
            self.path = DEFAULT_DIR / filename
        else:
            p = Path(path).expanduser()
            self.path = p / filename if p.suffix == "" else p
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.path.write_text("[]", encoding="utf-8")
        if using_default and migrate_legacy:
            legacy_path = CONFIG_DIR / filename
            if legacy_path != self.path and legacy_path.exists():
                try:
                    current = self.load()
                    legacy = json.loads(legacy_path.read_text(encoding="utf-8"))
                    if not current and isinstance(legacy, list) and legacy:
                        self.save(legacy)
                except (OSError, json.JSONDecodeError):
                    pass

    def load(self):
        try:
            text = self.path.read_text(encoding="utf-8").strip()
            if not text:
                return []
            data = json.loads(text)
            return data if isinstance(data, list) else []
        except Exception:
            return []

    def save(self, data):
        with tempfile.NamedTemporaryFile("w", dir=str(self.path.parent), delete=False, encoding="utf-8", suffix=".tmp") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            tmp = Path(f.name)
        try:
            _replace_with_retry(tmp, self.path)
        finally:
            tmp.unlink(missing_ok=True)

    def get_by_id(self, item_id):
        for item in self.load():
            if item.get("id") == item_id:
                return item
        return None

    def upsert(self, item):
        data = self.load()
        for i, old in enumerate(data):
            if old.get("id") == item.get("id"):
                data[i] = {**old, **item}
                self.save(data)
                return item
        data.append(item)
        self.save(data)
        return item


class CharacterStore:
    """Character records backed by the per-champion files and manifest."""

    def __init__(self, path=None):
        self._legacy = JsonStore(path, filename="characters.json", migrate_legacy=True) if path is not None else None
        self.files = ChampionFileStore() if path is None else None

    def load(self):
        return self._legacy.load() if self._legacy else self.files.load_characters()

    def get_by_id(self, item_id):
        if self._legacy:
            return self._legacy.get_by_id(item_id)
        return self.files.get_by_id(item_id)

    def upsert(self, item):
        if self._legacy:
            return self._legacy.upsert(item)
        return self.files.upsert(item, fetch_ratings=False)


class StageStore(JsonStore):
    def __init__(self, path=None):
        super().__init__(path, filename="stages.json", migrate_legacy=True)


class RatingStore:
    """Rating records stored inside each champion JSON file."""

    def __init__(self, path=None):
        self._legacy = JsonStore(path, filename="ratings.json", migrate_legacy=True) if path is not None else None
        self.files = ChampionFileStore() if path is None else None

    def load(self):
        if self._legacy:
            return self._legacy.load()
        ratings = []
        for character in self.files.load_characters():
            for rating in character.get("ratings", []):
                item = dict(rating)
                item.setdefault("character_id", character.get("id"))
                ratings.append(item)
        return ratings

    def upsert(self, item):
        if self._legacy:
            data = self._legacy.load()
            for index, old in enumerate(data):
                if old.get("character_id") == item.get("character_id") and old.get("stage_id") == item.get("stage_id"):
                    data[index] = {**old, **item}
                    self._legacy.save(data)
                    return item
            data.append(item)
            self._legacy.save(data)
            return item

        character = self.files.get_by_id(item.get("character_id"))
        if not character:
            return item
        ratings = list(character.get("ratings", []))
        for index, old in enumerate(ratings):
            if old.get("stage_id") == item.get("stage_id"):
                ratings[index] = {**old, **item}
                break
        else:
            ratings.append(item)
        self.files.upsert(character, ratings, character.get("stages", []), fetch_ratings=True)
        return item


class JobStore(JsonStore):
    def __init__(self, path=None):
        super().__init__(path or CONFIG_DIR, filename="scrape_jobs.json")


class ChampionFileStore:
    """Store full champion records plus compact aggregate summary indexes."""

    CHARACTER_SUMMARY_FIELDS = (
        "id", "name", "faction", "affinity", "aura", "image_url",
        "overall_rating", "source_url",
    )
    RATING_SUMMARY_FIELDS = (
        "character_id", "stage_id", "stage_name", "group", "score",
    )

    def __init__(self, directory=None):
        self.directory = Path(directory) if directory else DEFAULT_DIR
        self.directory.mkdir(parents=True, exist_ok=True)
        self.characters_directory = self.directory / "characters"
        self.characters_directory.mkdir(parents=True, exist_ok=True)
        self.manifest_path = self.directory / "champions.json"
        self._migrating_aggregates = False
        self._migrate_legacy_files()
        self._migrate_legacy_aggregates()
        if not (self.directory / "characters.json").exists() or not (self.directory / "ratings.json").exists():
            self.refresh_summary_indexes()

    def load_characters(self):
        characters = []
        for entry in self.load_manifest():
            filename = entry.get("file")
            if not filename:
                continue
            relative_path = Path(filename)
            if relative_path.is_absolute() or ".." in relative_path.parts:
                continue
            path = self.directory / relative_path
            try:
                record = json.loads(path.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            if isinstance(record, dict):
                characters.append(record)
        return characters

    def get_by_id(self, item_id):
        for character in self.load_characters():
            if character.get("id") == item_id:
                return character
        return None

    def _migrate_legacy_aggregates(self):
        """Merge legacy aggregate records into champion files and compact the indexes."""
        characters_path = self.directory / "characters.json"
        ratings_path = self.directory / "ratings.json"
        if not characters_path.exists() and not ratings_path.exists():
            return

        try:
            legacy_characters = json.loads(characters_path.read_text(encoding="utf-8")) if characters_path.exists() else []
            legacy_ratings = json.loads(ratings_path.read_text(encoding="utf-8")) if ratings_path.exists() else []
        except (OSError, json.JSONDecodeError):
            return
        if not isinstance(legacy_characters, list) or not isinstance(legacy_ratings, list):
            return
        if any(not isinstance(item, dict) or not item.get("id") for item in legacy_characters):
            return
        if any(not isinstance(item, dict) or not item.get("character_id") or not item.get("stage_id") for item in legacy_ratings):
            return
        if not any(set(item) - set(self.CHARACTER_SUMMARY_FIELDS) for item in legacy_characters) and not any(
            set(item) - set(self.RATING_SUMMARY_FIELDS) for item in legacy_ratings
        ):
            return

        ratings_by_character = {}
        for rating in legacy_ratings:
            character_id = rating.get("character_id") if isinstance(rating, dict) else None
            if character_id:
                ratings_by_character.setdefault(character_id, []).append(rating)

        existing_by_id = {
            character.get("id"): character
            for character in self.load_characters()
            if character.get("id")
        }
        manifest_by_id = {
            entry.get("id"): entry
            for entry in self.load_manifest()
            if entry.get("id")
        }
        self._migrating_aggregates = True
        try:
            migrated_character_ids = set()
            for character in legacy_characters:
                migrated_character_ids.add(character["id"])
                old = existing_by_id.get(character["id"], {})
                merged = {**old, **character}
                ratings = ratings_by_character.get(character["id"], old.get("ratings", []))
                stages = old.get("stages", [])
                merged["ratings"] = list(ratings)
                merged["stages"] = list(stages)
                filename = self.filename_for(merged)
                self._write_json(self.characters_directory / filename, merged)
                existing_by_id[character["id"]] = merged
                manifest_by_id[character["id"]] = {
                    "id": character["id"],
                    "name": merged.get("name"),
                    "file": f"characters/{filename}",
                }

            for character_id, ratings in ratings_by_character.items():
                if character_id in migrated_character_ids:
                    continue
                character = existing_by_id.get(character_id)
                if character:
                    updated = {**character, "ratings": list(ratings)}
                    filename = self.filename_for(updated)
                    self._write_json(self.characters_directory / filename, updated)
                    existing_by_id[character_id] = updated
                    manifest_by_id[character_id] = {
                        "id": character_id,
                        "name": updated.get("name"),
                        "file": f"characters/{filename}",
                    }

            manifest = sorted(
                manifest_by_id.values(),
                key=lambda item: (item.get("name") or "").casefold(),
            )
            self._write_json(self.manifest_path, manifest)
        finally:
            self._migrating_aggregates = False

        self.refresh_summary_indexes()

    def refresh_summary_indexes(self):
        characters = self.load_characters()
        summaries = [self._character_summary(character) for character in characters]
        ratings = [
            self._rating_summary(character.get("id"), rating)
            for character in characters
            for rating in character.get("ratings", [])
        ]
        self._write_compact_json(self.directory / "characters.json", summaries)
        self._write_compact_json(self.directory / "ratings.json", ratings)

    def _update_summary_indexes(self, character):
        if self._migrating_aggregates:
            return

        characters_path = self.directory / "characters.json"
        try:
            summaries = json.loads(characters_path.read_text(encoding="utf-8"))
            if not isinstance(summaries, list):
                raise ValueError("Character summary must be a list")
        except (OSError, json.JSONDecodeError, ValueError):
            self.refresh_summary_indexes()
            return
        summary = self._character_summary(character)
        summaries = [item for item in summaries if item.get("id") != character.get("id")]
        summaries.append(summary)
        summaries.sort(key=lambda item: (item.get("name") or "").casefold())
        self._write_compact_json(characters_path, summaries)

        ratings_path = self.directory / "ratings.json"
        try:
            ratings = json.loads(ratings_path.read_text(encoding="utf-8"))
            if not isinstance(ratings, list):
                raise ValueError("Rating summary must be a list")
        except (OSError, json.JSONDecodeError, ValueError):
            ratings = []
        ratings = [item for item in ratings if item.get("character_id") != character.get("id")]
        ratings.extend(
            self._rating_summary(character.get("id"), rating)
            for rating in character.get("ratings", [])
        )
        self._write_compact_json(ratings_path, ratings)

    @classmethod
    def _character_summary(cls, character):
        summary = {field: character.get(field) for field in cls.CHARACTER_SUMMARY_FIELDS}
        summary["file"] = f"characters/{cls.filename_for(character)}"
        summary["ratings_count"] = len(character.get("ratings") or [])
        return summary

    @classmethod
    def _rating_summary(cls, character_id, rating):
        item = dict(rating)
        item.setdefault("character_id", character_id)
        return {field: item.get(field) for field in cls.RATING_SUMMARY_FIELDS}

    def _migrate_legacy_files(self):
        """Move champion records from data/ into data/characters/."""
        manifest = self.load_manifest()
        changed = False
        for entry in manifest:
            filename = entry.get("file")
            if not filename:
                continue
            leaf = Path(filename).name
            old_path = self.directory / leaf
            new_path = self.characters_directory / leaf
            if old_path.exists() and not new_path.exists():
                old_path.replace(new_path)
            new_file = f"characters/{leaf}"
            if entry.get("file") != new_file:
                entry["file"] = new_file
                changed = True
        if changed:
            self._write_json(self.manifest_path, manifest)

    @staticmethod
    def filename_for(character):
        name = character.get("name") or character.get("id") or "unknown"
        slug = re.sub(r"[^a-z0-9]+", "-", str(name).lower()).strip("-") or "unknown"
        return f"{slug}.json"

    def upsert(self, character, ratings=(), stages=(), fetch_ratings=True):
        filename = self.filename_for(character)
        path = self.characters_directory / filename
        old = {}
        if path.exists():
            try:
                loaded = json.loads(path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    old = loaded
            except (OSError, json.JSONDecodeError):
                old = {}
        record = {**old, **character}
        if fetch_ratings:
            record["ratings"] = list(ratings)
            record["stages"] = list(stages)
        else:
            record["ratings"] = old.get("ratings", [])
            record["stages"] = old.get("stages", [])
        self._write_json(path, record)

        manifest = self.load_manifest()
        entry = {"id": character.get("id"), "name": character.get("name"), "file": f"characters/{filename}"}
        manifest = [
            item for item in manifest
            if Path(item.get("file", "")).name != filename
        ]
        manifest.append(entry)
        manifest.sort(key=lambda item: (item.get("name") or "").casefold())
        self._write_json(self.manifest_path, manifest)
        self._update_summary_indexes(record)
        return record

    def load_manifest(self):
        try:
            data = json.loads(self.manifest_path.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except (OSError, json.JSONDecodeError):
            return []

    @staticmethod
    def _write_json(path, data):
        with tempfile.NamedTemporaryFile(
            "w", dir=str(path.parent), delete=False, encoding="utf-8", suffix=".tmp"
        ) as output:
            json.dump(data, output, indent=2, ensure_ascii=False)
            temporary_path = Path(output.name)
        try:
            _replace_with_retry(temporary_path, path)
        finally:
            temporary_path.unlink(missing_ok=True)

    @staticmethod
    def _write_compact_json(path, data):
        with tempfile.NamedTemporaryFile(
            "w", dir=str(path.parent), delete=False, encoding="utf-8", suffix=".tmp"
        ) as output:
            json.dump(data, output, separators=(",", ":"), ensure_ascii=False)
            temporary_path = Path(output.name)
        try:
            _replace_with_retry(temporary_path, path)
        finally:
            temporary_path.unlink(missing_ok=True)
