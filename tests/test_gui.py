import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from rsl_tier import gui


class GuiTests(unittest.TestCase):
    def test_load_champion_data_joins_ratings_and_stage_names(self):
        characters = [{"id": "gnut", "name": "Gnut", "overall_rating": 5}]
        ratings = [{
            "character_id": "gnut",
            "stage_id": "dungeons-fire-knight",
            "group": "Dungeons",
            "stage_name": "Fire Knight",
            "score": 4.5,
        }]
        stages = [{
            "id": "dungeons-fire-knight",
            "display_name": "Dungeons: Fire Knight",
        }]
        with patch.object(gui, "CharacterStore") as character_store, \
                patch.object(gui, "RatingStore") as rating_store, \
                patch.object(gui, "StageStore") as stage_store:
            character_store.return_value.load.return_value = characters
            rating_store.return_value.load.return_value = ratings
            stage_store.return_value.load.return_value = stages

            result = gui.load_champion_data()

        self.assertEqual(result[0]["ratings"][0]["display_name"], "Dungeons: Fire Knight")

    def test_empty_store_returns_empty_collection(self):
        with patch.object(gui, "CharacterStore") as character_store:
            character_store.return_value.load.return_value = []
            self.assertEqual(gui.load_champion_data(), [])

    def test_render_html_escapes_script_closing_text(self):
        html = gui.render_html([{"name": "</script><script>alert(1)</script>"}])
        self.assertNotIn("</script><script>alert(1)", html)
        self.assertIn("\\u003c/script\\u003e", html)
        self.assertEqual(html.count("<script"), 2)

    def test_render_html_is_self_contained(self):
        html = gui.render_html([])
        self.assertNotIn("<link", html)
        self.assertNotIn("<script src=", html)
        self.assertNotIn("<link rel=\"stylesheet\"", html)

    def test_generate_gui_respects_output_and_no_open(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "custom.html"
            with patch.object(gui, "load_champion_data", return_value=[]), \
                    patch.object(gui.webbrowser, "open") as open_browser:
                result_path, count, opened = gui.generate_gui(path, open_browser=False)
                self.assertTrue(path.exists())

        self.assertEqual(result_path, path)
        self.assertEqual(count, 0)
        self.assertFalse(opened)
        open_browser.assert_not_called()


if __name__ == "__main__":
    unittest.main()
