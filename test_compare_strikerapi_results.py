import csv,json,tempfile,unittest
from datetime import datetime,timezone
from pathlib import Path
from compare_strikerapi_results import compare

class StrikerAPIResultReconciliationTests(unittest.TestCase):
    def setup_inputs(self,root,provider_score=(2,1),provider_home="Arsenal",duplicate=False,stale=False):
        root=Path(root)
        fixtures=root/"fixtures.csv"; observations=root/"observations.csv"
        provider=root/"provider.csv"; status=root/"status.json"
        with fixtures.open("w",newline="",encoding="utf-8") as f:
            w=csv.DictWriter(f,fieldnames=["match_key","league","kickoff_utc","home_team","away_team","match_status","is_completed","primary_retrieved_at_utc","primary_snapshot_sha256","primary_source_content_updated_at_utc",
                "primary_source_content_sha256","primary_source_content_freshness_status"])
            w.writeheader();w.writerow({"match_key":"m1","league":"Premier League","kickoff_utc":"2026-12-12T15:00:00Z",
                "home_team":"Arsenal","away_team":"Chelsea","match_status":"COMPLETED","is_completed":"true",
                "primary_retrieved_at_utc":"2026-12-12T23:00:00Z","primary_snapshot_sha256":"a"*64,
                "primary_source_content_updated_at_utc":"2026-12-12T22:00:00Z",
                "primary_source_content_sha256":"d"*64,"primary_source_content_freshness_status":"FRESH"})
        with observations.open("w",newline="",encoding="utf-8") as f:
            w=csv.DictWriter(f,fieldnames=["match_key","source","field","value","observed_at_utc","evidence_status","snapshot_sha256","source_url","upstream_latest_result_date"])
            w.writeheader()
            for field,value in [("home_goals",2),("away_goals",1)]:
                w.writerow({"match_key":"m1","source":"open-matchday","field":field,"value":value,
                    "observed_at_utc":"2026-12-12T23:00:00Z","evidence_status":"COMPLETED_MATCH_STAT",
                    "snapshot_sha256":"b"*64,"source_url":"https://source.example/results.csv","upstream_latest_result_date":"2026-12-12"})
        rows=[{"game_id":"p1","league":"Premier League","stage":"league","kickoff_utc":"2026-12-12T15:00:00Z",
            "home_team":provider_home,"away_team":"Chelsea","home_goals":provider_score[0],"away_goals":provider_score[1],
            "status":"final","retrieved_at_utc":"2026-12-12T23:30:00Z","source_response_sha256":"c"*64}]
        if duplicate: rows.append(dict(rows[0],game_id="p2"))
        with provider.open("w",newline="",encoding="utf-8") as f:
            w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
        last="2026-12-11T00:00:00Z" if stale else "2026-12-12T23:00:00Z"
        status.write_text(json.dumps({"as_of":"2026-12-12T23:30:00Z","datasets":[
            {"dataset":"games","status":"fresh" if not stale else "stale","last_updated":last}]}),encoding="utf-8")
        return provider,fixtures,observations,status

    def test_matching_score_is_verified(self):
        with tempfile.TemporaryDirectory() as d:
            paths=self.setup_inputs(d)
            result=compare(*paths,now=datetime(2026,12,13,tzinfo=timezone.utc))
            self.assertEqual(result["status"],"VERIFIED_NO_SCORE_CONFLICTS")
            self.assertEqual(result["matched"],1)
            self.assertEqual(result["score_agreements"],1)

    def test_score_conflict_is_reported_not_overwritten(self):
        with tempfile.TemporaryDirectory() as d:
            paths=self.setup_inputs(d,provider_score=(1,1))
            result=compare(*paths,now=datetime(2026,12,13,tzinfo=timezone.utc))
            self.assertEqual(result["status"],"VERIFIED_WITH_SCORE_CONFLICTS")
            self.assertEqual(result["score_conflicts"],1)

    def test_stale_upstream_primary_content_blocks_comparison(self):
        with tempfile.TemporaryDirectory() as d:
            paths=self.setup_inputs(d)
            provider,fixtures,observations,status=paths
            with fixtures.open(encoding="utf-8",newline="") as f:
                rows=list(csv.DictReader(f))
            rows[0]["primary_source_content_updated_at_utc"]="2026-12-01T00:00:00Z"
            with fixtures.open("w",newline="",encoding="utf-8") as f:
                w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
            result=compare(*paths,now=datetime(2026,12,13,tzinfo=timezone.utc))
            self.assertEqual(result["status"],"BLOCKED_SOURCE_FRESHNESS")
            self.assertFalse(result["freshness_gates"]["primary_source_content_fresh"])
            self.assertEqual(result["matched"],0)

    def test_primary_latest_result_behind_provider_blocks_even_if_build_was_recent(self):
        with tempfile.TemporaryDirectory() as d:
            paths=self.setup_inputs(d)
            provider,fixtures,observations,status=paths
            with observations.open(encoding="utf-8",newline="") as f:
                rows=list(csv.DictReader(f))
            for row in rows:
                row["upstream_latest_result_date"]="2026-12-01"
            with observations.open("w",encoding="utf-8",newline="") as f:
                w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
            result=compare(*paths,now=datetime(2026,12,13,tzinfo=timezone.utc))
            self.assertEqual(result["status"],"BLOCKED_SOURCE_FRESHNESS")
            self.assertFalse(result["freshness_gates"]["primary_latest_result_date_not_behind_provider"])
            self.assertEqual(result["matched"],0)

    def test_primary_latest_result_lagging_provider_blocks_comparison(self):
        with tempfile.TemporaryDirectory() as d:
            paths=self.setup_inputs(d)
            provider,fixtures,observations,status=paths
            with observations.open(encoding="utf-8",newline="") as f:
                rows=list(csv.DictReader(f))
            for row in rows:
                row["upstream_latest_result_date"]="2026-12-10"
            with observations.open("w",newline="",encoding="utf-8") as f:
                w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
            result=compare(*paths,now=datetime(2026,12,13,tzinfo=timezone.utc))
            self.assertEqual(result["status"],"BLOCKED_SOURCE_FRESHNESS")
            self.assertFalse(result["freshness_gates"]["primary_latest_result_date_not_behind_provider"])
            self.assertEqual(result["latest_result_lag_days"]["Premier League"],2)

    def test_stale_provider_games_dataset_blocks_comparison(self):
        with tempfile.TemporaryDirectory() as d:
            paths=self.setup_inputs(d,stale=True)
            result=compare(*paths,now=datetime(2026,12,13,tzinfo=timezone.utc))
            self.assertEqual(result["status"],"BLOCKED_SOURCE_FRESHNESS")
            self.assertEqual(result["matched"],0)

    def test_name_variants_are_not_fuzzy_matched(self):
        with tempfile.TemporaryDirectory() as d:
            paths=self.setup_inputs(d,provider_home="Arsenal FC")
            result=compare(*paths,now=datetime(2026,12,13,tzinfo=timezone.utc))
            self.assertEqual(result["unmatched"],1)
            self.assertEqual(result["matched"],0)
            self.assertEqual(result["status"],"NO_COMPARABLE_MATCHES")

    def test_old_provider_query_is_not_hidden_by_a_fresh_query(self):
        with tempfile.TemporaryDirectory() as d:
            paths=self.setup_inputs(d,duplicate=True)
            provider=paths[0]
            with provider.open(encoding="utf-8",newline="") as f:
                rows=list(csv.DictReader(f))
            rows[0]["retrieved_at_utc"]="2026-12-10T23:30:00Z"
            with provider.open("w",newline="",encoding="utf-8") as f:
                w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
            result=compare(*paths,now=datetime(2026,12,13,tzinfo=timezone.utc))
            self.assertEqual(result["status"],"BLOCKED_SOURCE_FRESHNESS")
            self.assertFalse(result["freshness_gates"]["provider_snapshot_recent"])

    def test_duplicate_exact_provider_candidates_are_ambiguous(self):
        with tempfile.TemporaryDirectory() as d:
            paths=self.setup_inputs(d,duplicate=True)
            result=compare(*paths,now=datetime(2026,12,13,tzinfo=timezone.utc))
            self.assertEqual(result["ambiguous"],1)
            self.assertEqual(result["matched"],0)

if __name__=="__main__":unittest.main()
