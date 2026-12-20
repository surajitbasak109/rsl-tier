import io
import unittest
from contextlib import redirect_stdout
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from rsl_tier import scraper


URL = "https://example.test/champion"
FETCH = {"basic": True, "ratings": False, "_delay": 0}


def page_html(name="Test Champion", rating="5"):
    return (
        f"<h1>{name}</h1>"
        f'<div id="overall-rating"><div class="raid-rating"><span>{rating}</span>'
        "</div></div>"
    )


class ScraperTests(unittest.TestCase):
    def test_gear_scrape_includes_stats_and_recommended_sets(self):
        recommendation = "".join(
            f'<div class="fusion-column-wrapper"><div class="fusion-title"><h3>{title}</h3></div>'
            f'<div class="fusion-text"><p>{value}</p></div></div>'
            for title, value in (
                ("Recommended PVE Stats", "ACC, SPD, C.RATE, C.DMG, DEF%"),
                ("Recommended PVE Artifact Sets", "Relentless, Perception, Reflex"),
                ("Recommended PVP Stats", "C.RATE, C.DMG, DEF%, SPD"),
                ("Recommended PVP Artifact Sets", "Stoneskin, Savage/Lethal"),
            )
        )
        html = page_html() + recommendation
        with patch.object(scraper, "fetch_html", return_value=html), \
                patch.object(scraper.time, "sleep"):
            result = scraper.scrape_champion(URL, {**FETCH, "gear": True})

        self.assertEqual(result["character"]["gear"], {
            "pve_stats": "ACC, SPD, C.RATE, C.DMG, DEF%",
            "pve_sets": "Relentless, Perception, Reflex",
            "pvp_stats": "C.RATE, C.DMG, DEF%, SPD",
            "pvp_sets": "Stoneskin, Savage/Lethal",
        })

    def test_static_rating_skips_browser(self):
        with patch.object(scraper, "fetch_html", return_value=page_html()), \
                patch.object(scraper, "fetch_rendered_html") as browser, \
                patch.object(scraper.time, "sleep"):
            result = scraper.scrape_champion(URL, FETCH)

        self.assertEqual(result["character"]["overall_rating"], 5.0)
        self.assertEqual(result["fetch_method"], "static")
        browser.assert_not_called()

    def test_missing_static_rating_uses_rendered_html(self):
        with patch.object(scraper, "fetch_html", return_value="<h1>Static Name</h1>"), \
                patch.object(scraper, "fetch_rendered_html", return_value=page_html(rating="4.5")), \
                patch.object(scraper.time, "sleep"):
            result = scraper.scrape_champion(URL, FETCH)

        self.assertEqual(result["character"]["overall_rating"], 4.5)
        self.assertEqual(result["character"]["name"], "Test Champion")
        self.assertEqual(result["fetch_method"], "rendered")

    def test_browser_timeout_continues_without_rating_and_warns(self):
        output = io.StringIO()
        with patch.object(scraper, "fetch_html", return_value="<h1>Test Champion</h1>"), \
                patch.object(scraper, "fetch_rendered_html", side_effect=TimeoutError("selector timeout")), \
                patch.object(scraper.time, "sleep"), redirect_stdout(output):
            result = scraper.scrape_champion(URL, FETCH)

        self.assertNotIn("overall_rating", result["character"])
        self.assertEqual(result["fetch_method"], "static")
        self.assertIn("Warning:", output.getvalue())

    def test_invalid_rating_text_is_not_saved(self):
        with patch.object(scraper, "fetch_html", return_value=page_html(rating="not a score")), \
                patch.object(scraper, "fetch_rendered_html") as browser, \
                patch.object(scraper.time, "sleep"):
            result = scraper.scrape_champion(URL, FETCH)

        self.assertNotIn("overall_rating", result["character"])
        browser.assert_not_called()

    def test_chromium_missing_error_has_install_command(self):
        class Chromium:
            def launch(self):
                raise RuntimeError("Executable doesn't exist at browser path")

        manager = MagicMock()
        manager.__enter__.return_value = SimpleNamespace(chromium=Chromium())
        with patch.object(scraper, "sync_playwright", return_value=manager):
            with self.assertRaisesRegex(RuntimeError, "python -m playwright install chromium"):
                scraper.fetch_rendered_html(URL, "test-agent")

    def test_context_and_browser_close_after_navigation_failure(self):
        closed = {"context": False, "browser": False}

        class Page:
            def goto(self, *_args, **_kwargs):
                raise RuntimeError("navigation failed")

        class Context:
            def new_page(self):
                return Page()

            def close(self):
                closed["context"] = True

        class Browser:
            def new_context(self, **_kwargs):
                return Context()

            def close(self):
                closed["browser"] = True

        manager = MagicMock()
        manager.__enter__.return_value = SimpleNamespace(
            chromium=SimpleNamespace(launch=lambda: Browser())
        )
        with patch.object(scraper, "sync_playwright", return_value=manager):
            with self.assertRaisesRegex(RuntimeError, "navigation failed"):
                scraper.fetch_rendered_html(URL, "test-agent")

        self.assertEqual(closed, {"context": True, "browser": True})

    def test_delay_runs_even_when_static_fetch_fails(self):
        with patch.object(scraper, "fetch_html", side_effect=RuntimeError("HTTP error")), \
                patch.object(scraper.time, "sleep") as sleep:
            with self.assertRaisesRegex(RuntimeError, "HTTP error"):
                scraper.scrape_champion(URL, {**FETCH, "_delay": 0.25})

        sleep.assert_called_once_with(0.25)


if __name__ == "__main__":
    unittest.main()
