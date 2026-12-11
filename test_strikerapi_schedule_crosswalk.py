import unittest
from strikerapi_schedule_crosswalk import reconcile

class ScheduleCrosswalkTests(unittest.TestCase):
    def test_exact_home_away_date_match(self):
        fixtures=[{"date":"2026-12-12","league":"Premier League","home_team":"Arsenal","away_team":"Chelsea"}]
        games=[{"date":"2026-12-12","game_id":"123","home":{"name":"Arsenal","team_id":"1"},"away":{"name":"Chelsea","team_id":"2"}}]
        row=reconcile(fixtures,games)[0]
        self.assertEqual(row["striker_game_id"],"123")
        self.assertEqual(row["match_status"],"MATCHED_EXACT_HOME_AWAY_DATE")
    def test_no_reverse_or_fuzzy_match(self):
        fixtures=[{"date":"2026-12-12","league":"Premier League","home_team":"Arsenal","away_team":"Chelsea"}]
        games=[{"date":"2026-12-12","game_id":"123","home":{"name":"Chelsea"},"away":{"name":"Arsenal"}}]
        self.assertEqual(reconcile(fixtures,games)[0]["match_status"],"UNMATCHED")
    def test_ambiguous_exact_candidates_are_not_joined(self):
        fixtures=[{"date":"2026-12-12","league":"Premier League","home_team":"Arsenal","away_team":"Chelsea"}]
        games=[{"date":"2026-12-12","game_id":"1","home":{"name":"Arsenal"},"away":{"name":"Chelsea"}},
               {"date":"2026-12-12","game_id":"2","home":{"name":"Arsenal"},"away":{"name":"Chelsea"}}]
        self.assertEqual(reconcile(fixtures,games)[0]["match_status"],"AMBIGUOUS_MULTIPLE_EXACT")

if __name__ == "__main__": unittest.main()
