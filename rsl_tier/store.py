import json
import tempfile
from pathlib import Path

DEFAULT_DIR = Path.home() / ".config" / "rsl-tier"


class JsonStore:
    def __init__(self, path=None, filename="store.json"):
        if path is None:
            self.path = DEFAULT_DIR / filename
        else:
            p = Path(path).expanduser()
            self.path = p / filename if p.suffix == "" else p
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.path.write_text("[]", encoding="utf-8")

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
        tmp.replace(self.path)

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
        super().__init__(path, filename="characters.json")


class StageStore(JsonStore):
    def __init__(self, path=None):
        super().__init__(path, filename="stages.json")


class RatingStore(JsonStore):
    def __init__(self, path=None):
        super().__init__(path, filename="ratings.json")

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
        super().__init__(path, filename="scrape_jobs.json")
