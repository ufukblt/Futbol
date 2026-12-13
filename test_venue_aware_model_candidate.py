import unittest
from datetime import date
from venue_aware_model_candidate import predict_venue_aware, _team_venue_rows

class VenueAwareCandidateTests(unittest.TestCase):
    def setUp(self):
        self.rows = []
        for i in range(4):
            day = date(2026, 1, i + 1)
            self.rows.append({"league":"Premier League","date":day,
                              "home":"Home FC","away":f"Opponent {i}",
                              "home_key":"homefc","away_key":f"opp{i}",
                              "hg":2,"ag":1,"hxg":1.8,"axg":0.9})
            self.rows.append({"league":"Premier League","date":day,
                              "home":f"Opponent {i}","away":"Away FC",
                              "home_key":f"opp{i}","away_key":"awayfc",
                              "hg":1,"ag":2,"hxg":0.9,"axg":1.8})

    def test_home_team_home_matches_and_away_team_away_matches_only(self):
        home = _team_venue_rows(self.rows, "Premier League", "homefc", "home")
        away = _team_venue_rows(self.rows, "Premier League", "awayfc", "away")
        self.assertEqual(len(home), 4)
        self.assertEqual(len(away), 4)
        self.assertTrue(all(r["home_key"] == "homefc" for r in home))
        self.assertTrue(all(r["away_key"] == "awayfc" for r in away))

    def test_prediction_is_available_with_minimum_venue_history(self):
        result = predict_venue_aware(self.rows, "Premier League", "homefc",
                                     "awayfc", "form", before_date="2026-02-01")
        self.assertIsNotNone(result)
        self.assertEqual(result["model_variant"], "venue-aware-challenger-v1")
        self.assertEqual(result["home_venue_matches"], 4)
        self.assertEqual(result["away_venue_matches"], 4)
        self.assertEqual(result["promotion_status"], "NOT_EVALUATED")

    def test_same_day_and_future_rows_are_excluded(self):
        future = dict(self.rows[0], date=date(2026, 2, 1), hg=9, ag=0)
        rows = self.rows + [future]
        result = predict_venue_aware(rows, "Premier League", "homefc",
                                     "awayfc", "form", before_date="2026-02-01")
        self.assertEqual(result["home_venue_matches"], 4)

    def test_insufficient_venue_history_returns_none(self):
        result = predict_venue_aware(self.rows[:2], "Premier League", "homefc",
                                     "awayfc", "form", before_date="2026-02-01",
                                     min_history=3)
        self.assertIsNone(result)

    def test_missing_xg_is_not_imputed(self):
        rows = [dict(r, hxg=None) if r["away_key"] == "awayfc" else r for r in self.rows]
        result = predict_venue_aware(rows, "Premier League", "homefc",
                                     "awayfc", "xg", before_date="2026-02-01")
        self.assertIsNone(result)

    def test_invalid_kind_rejected(self):
        with self.assertRaises(ValueError):
            predict_venue_aware(self.rows, "Premier League", "homefc",
                                "awayfc", "mixed", before_date="2026-02-01")

if __name__ == "__main__":
    unittest.main()
