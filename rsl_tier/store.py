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


class CharacterStore(JsonStore):
    def __init__(self, path=None):
        super().__init__(path, filename="characters.json", migrate_legacy=True)


class StageStore(JsonStore):
    def __init__(self, path=None):
        super().__init__(path, filename="stages.json", migrate_legacy=True)


class RatingStore(JsonStore):
    def __init__(self, path=None):
        super().__init__(path, filename="ratings.json", migrate_legacy=True)

    def upsert(self, item):
        data = self.load()
        for i, old in enumerate(data):
            if old.get("character_id") == item.get("character_id") and old.get("stage_id") == item.get("stage_id"):
                data[i] = {**old, **item}
                self.save(data)
                return item
        data.append(item)
        self.save(data)
        return item


class JobStore(JsonStore):
    def __init__(self, path=None):
        super().__init__(path or CONFIG_DIR, filename="scrape_jobs.json")


class ChampionFileStore:
    """Store one Netlify-ready JSON file per champion, plus a fetch manifest."""

    def __init__(self, directory=None):
        self.directory = Path(directory) if directory else DEFAULT_DIR
        self.directory.mkdir(parents=True, exist_ok=True)
        self.characters_directory = self.directory / "characters"
        self.characters_directory.mkdir(parents=True, exist_ok=True)
        self.manifest_path = self.directory / "champions.json"
        self._migrate_legacy_files()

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
