import unittest
from contextlib import redirect_stdout
from io import StringIO
from unittest.mock import patch

from rsl_tier import cli


class MemoryStore:
    def __init__(self, record=None):
        self.record = record
        self.items = []

    def get_by_id(self, item_id):
        if self.record and self.record.get("id") == item_id:
            return self.record
        return None

    def upsert(self, item):
        if self.record and self.record.get("id") == item.get("id"):
            self.record = {**self.record, **item}
        else:
            self.record = dict(item)
        self.items.append(item)
        return item


class CliScrapeMergeTests(unittest.TestCase):
    def _run_scrape(self, fetch, old_character):
        character_store = MemoryStore(old_character)
        stage_store = MemoryStore()
        rating_store = MemoryStore()
        result = {
            "character": {"id": "gnut", "name": "Gnut", "source_url": "https://example.test/gnut"},
            "stages": [],
            "ratings": [],
            "ids": {},
            "fetch_method": "static",
        }
        with patch.object(cli, "scrape_champion", return_value=result), \
                patch.object(cli, "CharacterStore", return_value=character_store), \
                patch.object(cli, "StageStore", return_value=stage_store), \
                patch.object(cli, "RatingStore", return_value=rating_store), \
                patch.object(cli, "ChampionFileStore"):
            cli.do_scrape("https://example.test/gnut", {"fetch": fetch, "delay_seconds": 0})
        return character_store.record

    def test_enabled_aura_replaces_old_text(self):
        saved = self._run_scrape(
            {"aura": True},
            {"id": "gnut", "aura": "Log In Clan vs Clan Starts in..."},
        )
        self.assertIsNone(saved["aura"])

    def test_disabled_aura_preserves_saved_text(self):
        saved = self._run_scrape(
            {"aura": False},
            {"id": "gnut", "aura": "Saved aura"},
        )
        self.assertEqual(saved["aura"], "Saved aura")

    def test_enabled_aura_saves_new_text(self):
        character_store = MemoryStore({"id": "gnut", "aura": "Old aura"})
        result = {
            "character": {"id": "gnut", "name": "Gnut", "aura": "Increases Ally ACC in Dungeons by 80"},
            "stages": [], "ratings": [], "ids": {}, "fetch_method": "static",
        }
        with patch.object(cli, "scrape_champion", return_value=result), \
                patch.object(cli, "CharacterStore", return_value=character_store), \
                patch.object(cli, "StageStore", return_value=MemoryStore()), \
                patch.object(cli, "RatingStore", return_value=MemoryStore()), \
                patch.object(cli, "ChampionFileStore"):
            cli.do_scrape("https://example.test/gnut", {"fetch": {"aura": True}, "delay_seconds": 0})
        self.assertEqual(character_store.record["aura"], "Increases Ally ACC in Dungeons by 80")

    def test_scrape_clears_old_tip_content(self):
        saved = self._run_scrape(
            {"aura": True},
            {"id": "gnut", "tip": "Log In Clan vs Clan Starts soon"},
        )
        self.assertIsNone(saved["tip"])

    def test_menu_option_three_opens_gui(self):
        output = StringIO()
        with patch.object(cli, "load_config", return_value={"fetch": {}}), \
                patch.object(cli, "do_gui") as open_gui, \
                patch("builtins.input", side_effect=["3", "0"]), \
                redirect_stdout(output):
            cli.interactive_menu()

        open_gui.assert_called_once_with()
        self.assertIn("3. Open GUI viewer", output.getvalue())
        self.assertIn("8. Show champion", output.getvalue())


if __name__ == "__main__":
    unittest.main()
