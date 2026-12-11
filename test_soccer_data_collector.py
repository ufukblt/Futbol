import unittest
from soccer_data_collector import ApiClient, normalize_stats

class SoccerDataCollectorTests(unittest.TestCase):
    def test_missing_key_fails_closed(self):
        with self.assertRaisesRegex(ValueError,"SOCCER_DATA_KEY"):
            ApiClient("")

    def test_budget_is_enforced_before_network(self):
        c=ApiClient("test-key",budget=0)
        with self.assertRaisesRegex(RuntimeError,"LOCAL_DAILY_BUDGET_REACHED"):
            c.get("/health")

    def test_normalizes_real_stat_schema_and_keeps_nulls(self):
        payload={"data":{"match_id":"m1","overview":{
          "expected_goals":{"all":{"home":1.2,"away":0.7}},
          "big_chances":{"all":{"home":3,"away":1}},
          "corner_kicks":{"all":{"home":4,"away":2}},
          "yellow_cards":{"all":{"home":2,"away":3}},
          "red_cards":{"all":{"home":0,"away":0}}},
          "shots":{"total_shots":{"all":{"home":12,"away":8}},
          "shots_on_target":{"all":{"home":5,"away":3}}}}}
        match={"id":"m1","competition_id":"c1","season_id":"s1","competition_name":"Premier League",
          "utc_date":"2026-12-12T15:00:00Z","home_team":{"name":"A"},"away_team":{"name":"B"},
          "status":"finished","xg_available":True}
        row=normalize_stats(payload,match,"2026-12-11T00:00:00+00:00")
        self.assertEqual(row["home_xg"],1.2)
        self.assertEqual(row["away_big_chances"],1)
        self.assertEqual(row["home_shots_on_target"],5)
        self.assertIsNone(row["home_npxg"])

    def test_null_stats_are_not_zero(self):
        row=normalize_stats({"data":{"overview":{},"shots":{}}},{"id":"m2"},"stamp")
        self.assertIsNone(row["home_xg"])
        self.assertIsNone(row["home_shots"])

if __name__=="__main__": unittest.main()
