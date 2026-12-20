import json
import tempfile
import unittest
from pathlib import Path

from rsl_tier.store import ChampionFileStore


class ChampionFileStoreTests(unittest.TestCase):
    def test_upsert_writes_named_record_and_manifest(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ChampionFileStore(directory)
            record = store.upsert(
                {"id": "gnut", "name": "Gnut", "aura": "Increases Ally ACC"},
                [{"group": "Dungeons", "stage_name": "Fire Knight", "score": 5}],
                [{"id": "dungeons-fire-knight", "display_name": "Dungeons: Fire Knight"}],
            )

            champion_path = Path(directory) / "gnut.json"
            manifest_path = Path(directory) / "champions.json"
            self.assertEqual(json.loads(champion_path.read_text(encoding="utf-8")), record)
            self.assertEqual(json.loads(manifest_path.read_text(encoding="utf-8")), [{
                "id": "gnut", "name": "Gnut", "file": "gnut.json"
            }])

    def test_upsert_updates_same_manifest_entry(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ChampionFileStore(directory)
            store.upsert({"id": "gnut", "name": "Gnut", "aura": "Old"})
            store.upsert({"id": "gnut", "name": "Gnut", "aura": "New"})

            manifest = store.load_manifest()
            record = json.loads((Path(directory) / "gnut.json").read_text(encoding="utf-8"))
            self.assertEqual(len(manifest), 1)
            self.assertEqual(record["aura"], "New")

    def test_disabled_ratings_preserve_existing_ratings(self):
        with tempfile.TemporaryDirectory() as directory:
            store = ChampionFileStore(directory)
            store.upsert(
                {"id": "gnut", "name": "Gnut"},
                [{"stage_name": "Spider", "score": 5}],
                [{"id": "dungeons-spider"}],
            )
            record = store.upsert(
                {"id": "gnut", "name": "Gnut", "aura": "Updated"},
                [], [], fetch_ratings=False,
            )
            self.assertEqual(record["ratings"], [{"stage_name": "Spider", "score": 5}])
            self.assertEqual(record["stages"], [{"id": "dungeons-spider"}])


if __name__ == "__main__":
    unittest.main()
