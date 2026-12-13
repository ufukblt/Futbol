import json,unittest
from datetime import datetime,timezone
from collect_free_data import parse_build_summary

class OpenMatchdayBuildSummaryTests(unittest.TestCase):
    def payload(self,generated="2026-12-12T14:19:45Z"):
        return json.dumps({"season":"2627","generated_utc":generated,"leagues":[
            {"league":"Premier League","folder":"data/ENG_1_premier-league","latest":"2026-12-06","results":140,"fixtures":240}
        ]}).encode()

    def test_current_upstream_build_is_fresh_and_hashed(self):
        result=parse_build_summary(self.payload(),datetime(2026,12,13,tzinfo=timezone.utc))
        self.assertEqual(result["freshness_status"],"FRESH")
        self.assertEqual(result["league_summary"]["ENG_1_premier-league"]["latest_result_date"],"2026-12-06")
        self.assertEqual(len(result["sha256"]),64)

    def test_old_upstream_build_is_stale_even_when_downloaded_now(self):
        result=parse_build_summary(self.payload("2026-12-01T00:00:00Z"),datetime(2026,12,13,tzinfo=timezone.utc))
        self.assertEqual(result["freshness_status"],"STALE")

    def test_naive_timestamp_is_rejected(self):
        with self.assertRaisesRegex(ValueError,"must include timezone"):
            parse_build_summary(self.payload("2026-12-12T14:19:45"),datetime(2026,12,13,tzinfo=timezone.utc))

    def test_wrong_season_is_rejected(self):
        payload=json.dumps({"season":"2526","generated_utc":"2026-12-12T14:19:45Z","leagues":[]}).encode()
        with self.assertRaisesRegex(ValueError,"season mismatch"):
            parse_build_summary(payload,datetime(2026,12,13,tzinfo=timezone.utc))

# Re-export the XG Mind archive tests so the current base-branch CI test list executes them too.\nfrom test_collect_xgmind_archive import XGMindArchiveTests
from test_xgmind_bootstrap_priors import XGMindBootstrapPriorTests\n\nif __name__=="__main__":unittest.main()
