import hashlib
import tempfile
import unittest
from pathlib import Path

from openfootball_historical import parse_source_text
from openfootball_multiseason import (
    collect, season_label, source_path, expected_match_count,
)

class OpenFootballMultiSeasonTests(unittest.TestCase):
    def test_season_paths_cover_all_five_leagues(self):
        season = "2014-15"
        self.assertEqual(source_path("Premier League", 2014), f"{season}/1-premierleague.txt")
        self.assertEqual(source_path("La Liga", 2014), f"{season}/1-liga.txt")
        self.assertEqual(source_path("Bundesliga", 2014), f"{season}/1-bundesliga.txt")
        self.assertEqual(source_path("Serie A", 2014), f"{season}/1-seriea.txt")
        self.assertEqual(source_path("Ligue 1", 2014), f"france/{season}_fr1.txt")
        self.assertEqual(season_label(2025), "2025-26")

    def test_expected_completed_match_counts_include_league_format_changes(self):
        self.assertEqual(expected_match_count("Premier League", 2014), 380)
        self.assertEqual(expected_match_count("La Liga", 2025), 380)
        self.assertEqual(expected_match_count("Bundesliga", 2014), 306)
        self.assertEqual(expected_match_count("Serie A", 2025), 380)
        self.assertEqual(expected_match_count("Ligue 1", 2018), 380)
        self.assertEqual(expected_match_count("Ligue 1", 2019), 279)
        self.assertEqual(expected_match_count("Ligue 1", 2023), 306)

    def test_multi_season_collection_hashes_and_counts_every_source(self):
        def fake_fetcher(url):
            year = 2014 if "2014-15" in url else 2015
            if "1-premierleague" in url:
                league = "Premier League"
            elif "1-liga" in url:
                league = "La Liga"
            elif "1-bundesliga" in url:
                league = "Bundesliga"
            elif "1-seriea" in url:
                league = "Serie A"
            elif "_fr1" in url:
                league = "Ligue 1"
            else:
                raise AssertionError(f"unexpected source URL: {url}")
            expected = expected_match_count(league, year)
            lines = [f"# Matches {expected}", f"Fri Aug 22 {year}"]
            lines.extend(f"  20:30  Home {i}  1-0  Away {i}" for i in range(expected))
            return ("\n".join(lines) + "\n").encode("utf-8")

        with tempfile.TemporaryDirectory() as temp_dir:
            result = collect(Path(temp_dir), fetcher=fake_fetcher, first_season=2014, last_season=2015)
            expected_total = sum(
                expected_match_count(league, year)
                for league in ("Premier League", "La Liga", "Bundesliga", "Serie A", "Ligue 1")
                for year in (2014, 2015)
            )
            self.assertEqual(result["total_matches"], expected_total)
            self.assertEqual(result["source_files"], 10)
            self.assertTrue(all(value == 2 * expected_match_count(league, 2014)
                                for league, value in result["league_totals"].items()))
            csv_path = Path(temp_dir) / result["csv_file"]
            self.assertEqual(hashlib.sha256(csv_path.read_bytes()).hexdigest(), result["csv_sha256"])

    def test_incomplete_season_file_fails_closed(self):
        def incomplete_fetcher(url):
            return b"# Matches 380\nFri Aug 22 2014\n  20:30  Home  1-0  Away\n"
        with tempfile.TemporaryDirectory() as temp_dir:
            with self.assertRaisesRegex(ValueError, "expected 380 completed results"):
                collect(Path(temp_dir), fetcher=incomplete_fetcher, first_season=2014, last_season=2014)

    def test_rejects_out_of_range_or_reversed_seasons(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            with self.assertRaises(ValueError):
                collect(Path(temp_dir), first_season=2013, last_season=2015)
            with self.assertRaises(ValueError):
                collect(Path(temp_dir), first_season=2020, last_season=2019)

    def test_postponed_fixtures_do_not_trigger_false_year_rollover(self):
        source = """= Test League
Thu Aug 22 2019
  20:30  Club A  1-0  Club B
Sat Feb 29
  20:30  Club C  2-0  Club D
Fri Apr 10
  20:30  Club E  0-0  Club F
Tue Feb 18
  20:30  Club G  1-1  Club H
"""
        rows = parse_source_text(source, "Test League", season_start=2019, season_label="2019-20")
        self.assertEqual([row["date"] for row in rows], [
            "2019-08-22", "2020-02-29", "2020-04-10", "2020-02-18"
        ])
        self.assertTrue(all(row["season"] == "2019-20" for row in rows))

if __name__ == "__main__":
    unittest.main()
