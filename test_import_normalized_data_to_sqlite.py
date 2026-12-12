import csv
import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from import_normalized_data_to_sqlite import import_normalized, team_id
from canonical_match_id import canonical_match_id
from v64_database import initialize_database


class V64NormalizedImporterTests(unittest.TestCase):
    def _write_csv(self, path, fields, rows):
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)

    def test_import_preserves_provenance_missing_values_and_team_stats(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fixture_path = root / "fixtures.csv"
            observation_path = root / "observations.csv"
            database = root / "futbol.sqlite"
            sha = "a" * 64
            fixture = {
                "match_key": "abc123", "league": "Premier League",
                "kickoff_utc": "2026-12-20T15:00:00Z",
                "home_team": "Arsenal", "away_team": "Coventry",
                "league_id": "premier_league", "season_id": "2026/27",
                "home_team_id": "premier_league:arsenal", "away_team_id": "premier_league:coventrycity",
                "canonical_match_id": canonical_match_id("premier_league","2026/27","2026-12-20T15:00:00Z","premier_league:arsenal","premier_league:coventrycity"),
                "match_status": "COMPLETED", "primary_source": "open-matchday",
                "primary_snapshot_sha256": sha,
                "primary_retrieved_at_utc": "2026-12-13T10:00:00Z"
            }
            self._write_csv(fixture_path, list(fixture), [fixture])
            rows = [
                {"match_key":"abc123","source":"open-matchday","field":"home_goals","value":"2","source_record_id":"f"*64,
                 "event_at_utc":"2026-12-20T15:00:00Z","validation_status":"UNVERIFIED_SOURCE_STAT","observed_at_utc":"2026-12-13T10:00:00Z","evidence_status":"COMPLETED_MATCH_STAT",
                 "source_event_id":"","source_url":"https://source/results.csv","snapshot_sha256":sha},
                {"match_key":"abc123","source":"open-matchday","field":"away_goals","value":"1",
                 "observed_at_utc":"2026-12-13T10:00:00Z","evidence_status":"COMPLETED_MATCH_STAT",
                 "source_event_id":"","source_url":"https://source/results.csv","snapshot_sha256":sha},
                {"match_key":"abc123","source":"open-matchday","field":"half_home_goals","value":"1",
                 "observed_at_utc":"2026-12-13T10:00:00Z","evidence_status":"COMPLETED_MATCH_STAT",
                 "source_event_id":"","source_url":"https://source/results.csv","snapshot_sha256":sha},
                {"match_key":"abc123","source":"open-matchday","field":"half_away_goals","value":"0",
                 "observed_at_utc":"2026-12-13T10:00:00Z","evidence_status":"COMPLETED_MATCH_STAT",
                 "source_event_id":"","source_url":"https://source/results.csv","snapshot_sha256":sha},
                {"match_key":"abc123","source":"open-matchday","field":"home_corners","value":"7",
                 "observed_at_utc":"2026-12-13T10:00:00Z","evidence_status":"COMPLETED_MATCH_STAT",
                 "source_event_id":"","source_url":"https://source/results.csv","snapshot_sha256":sha},
                {"match_key":"abc123","source":"espn","field":"espn_event_id","value":"123",
                 "observed_at_utc":"2026-12-13T10:00:00Z","evidence_status":"MATCHED_EXACT_RECONCILIATION",
                 "source_event_id":"123","source_url":"https://espn.test/event/123","snapshot_sha256":"b"*64},
                {"match_key":"abc123","source":"espn","field":"espn_bad_event_id","value":"999",
                 "observed_at_utc":"2026-12-13T10:00:00Z","evidence_status":"MATCHED_EXACT_RECONCILIATION",
                 "source_event_id":"999","source_url":"","snapshot_sha256":""}
            ]
            self._write_csv(observation_path, list(rows[0]), rows)
            initialize_database(database)
            result = import_normalized(fixture_path, observation_path, database,
                                       now="2026-12-13T11:00:00Z")
            self.assertEqual(result["fixtures_imported"], 1)
            self.assertEqual(result["observations_imported"], 6)
            self.assertEqual(result["observations_skipped_missing_provenance"], 1)
            with sqlite3.connect(database) as conn:
                match = conn.execute("SELECT match_id,match_status FROM matches").fetchone()
                self.assertTrue(match[0].startswith("match_"))
                self.assertEqual(match[1], "COMPLETED")
                canonical_id = match[0]
                score = conn.execute("SELECT home_goals,away_goals,half_home_goals,half_away_goals,verification_status,source_record_id,source_url,event_at_utc,captured_at_utc,license_status,validation_status,internal_row_id,source_record_ids_json FROM match_results").fetchone()
                self.assertEqual(score[:5], (2,1,1,0,"UNVERIFIED"))
                # Only one of several contributing rows has a native record ID;
                # do not misrepresent it as the ID for the aggregate result.
                self.assertIsNone(score[5])
                self.assertEqual(score[6:11], ("https://source/results.csv","2026-12-20T15:00:00+00:00","2026-12-13T10:00:00+00:00","RESTRICTED","UNVERIFIED"))
                self.assertTrue(score[11].startswith("row:"))
                self.assertEqual(json.loads(score[12]), ["f" * 64])
                stats = conn.execute("SELECT corners,source_url,captured_at_utc,license_status,validation_status FROM team_statistics WHERE team_id=(SELECT team_id FROM teams WHERE canonical_name='Arsenal')").fetchone()
                self.assertEqual(stats, (7.0,"https://source/results.csv","2026-12-13T10:00:00+00:00","RESTRICTED","NORMALIZED_SINGLE_SOURCE"))
                observation = conn.execute("SELECT source_record_id,source_url,data_status,event_at_utc,validation_status FROM match_observations WHERE match_id=? AND field_name='home_goals'", (canonical_id,)).fetchone()
                self.assertEqual(observation, ("f"*64,"https://source/results.csv","UNVERIFIED","2026-12-20T15:00:00+00:00","UNVERIFIED_SOURCE_STAT"))
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM xg_observations").fetchone()[0], 0)
                aliases = conn.execute("SELECT COUNT(*) FROM team_aliases WHERE approval_status='APPROVED'").fetchone()[0]
                self.assertEqual(aliases, 2)
                espn = conn.execute("SELECT data_status,license_status,source_record_id FROM match_observations WHERE source_id='espn'").fetchone()
                self.assertEqual(espn, ("UNVERIFIED","UNKNOWN","123"))

    def test_import_preserves_source_record_ids_and_event_timestamps(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fixture_path = root / 'fixtures.csv'
            observation_path = root / 'observations.csv'
            database = root / 'futbol.sqlite'
            sha = 'c' * 64
            home_id, away_id = 'premier_league:arsenal', 'premier_league:coventrycity'
            fixture = {
                'match_key': 'prov1', 'league': 'Premier League',
                'kickoff_utc': '2026-12-20T15:00:00Z', 'home_team': 'Arsenal', 'away_team': 'Coventry',
                'season_id': '2026/27', 'home_team_id': home_id, 'away_team_id': away_id,
                'canonical_match_id': canonical_match_id('premier_league','2026/27','2026-12-20T15:00:00Z',home_id,away_id),
                'primary_source': 'open-matchday', 'primary_snapshot_sha256': sha,
                'primary_retrieved_at_utc': '2026-12-13T10:00:00Z', 'match_status': 'COMPLETED'
            }
            self._write_csv(fixture_path, list(fixture), [fixture])
            rows = [
                {'match_key':'prov1','source':'open-matchday','field':'home_goals','value':'2',
                 'observed_at_utc':'2026-12-13T10:00:00Z','captured_at_utc':'2026-12-13T10:00:00Z',
                 'event_at_utc':'2026-12-20T15:00:00Z','source_record_id':'internal-home-goals',
                 'evidence_status':'COMPLETED_MATCH_STAT','source_event_id':'',
                 'source_url':'https://source/results.csv','snapshot_sha256':sha},
                {'match_key':'prov1','source':'open-matchday','field':'away_goals','value':'1',
                 'observed_at_utc':'2026-12-13T10:00:00Z','captured_at_utc':'2026-12-13T10:00:00Z',
                 'event_at_utc':'2026-12-20T15:00:00Z','source_record_id':'internal-away-goals',
                 'evidence_status':'COMPLETED_MATCH_STAT','source_event_id':'',
                 'source_url':'https://source/results.csv','snapshot_sha256':sha},
                {'match_key':'prov1','source':'open-matchday','field':'home_corners','value':'7',
                 'observed_at_utc':'2026-12-13T10:00:00Z','captured_at_utc':'2026-12-13T10:00:00Z',
                 'event_at_utc':'2026-12-20T15:00:00Z','source_record_id':'internal-home-corners',
                 'evidence_status':'COMPLETED_MATCH_STAT','source_event_id':'',
                 'source_url':'https://source/results.csv','snapshot_sha256':sha}
            ]
            self._write_csv(observation_path, list(rows[0]), rows)
            initialize_database(database)
            import_normalized(fixture_path, observation_path, database, now='2026-12-13T11:00:00Z')
            with sqlite3.connect(database) as conn:
                observation = conn.execute("SELECT source_record_id,event_at_utc FROM match_observations WHERE field_name='home_goals'").fetchone()
                self.assertEqual(observation, ('internal-home-goals','2026-12-20T15:00:00+00:00'))
                result = conn.execute('SELECT source_record_id,internal_row_id,event_at_utc,source_record_ids_json FROM match_results').fetchone()
                # Multiple source rows contribute to this aggregate result, so there is
                # no single provider-native source_record_id for the aggregate.
                self.assertIsNone(result[0])
                self.assertTrue(result[1].startswith("row:"))
                self.assertEqual(result[2], '2026-12-20T15:00:00+00:00')
                self.assertEqual(json.loads(result[3]), ["internal-away-goals", "internal-home-goals"])
                stat = conn.execute('SELECT source_record_id,internal_row_id,event_at_utc,source_record_ids_json FROM team_statistics').fetchone()
                self.assertEqual(stat[0], 'internal-home-corners')
                self.assertTrue(stat[1].startswith("row:"))
                self.assertEqual(stat[2], '2026-12-20T15:00:00+00:00')
                self.assertEqual(json.loads(stat[3]), ["internal-home-corners"])
    def test_alias_variants_share_canonical_team_id_across_sources(self):
        open_matchday = team_id("premier_league", "Premier League", "Man Utd", "Open-Matchday")
        openfootball = team_id("premier_league", "Premier League", "Manchester United FC", "OpenFootball")
        espn = team_id("premier_league", "Premier League", "Manchester United", "ESPN")
        self.assertEqual(open_matchday, openfootball)
        self.assertEqual(openfootball, espn)

    def test_import_is_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fixture_path = root / "fixtures.csv"
            observation_path = root / "observations.csv"
            database = root / "futbol.sqlite"
            sha = "b" * 64
            fixture = {"match_key":"m2","league":"La Liga","kickoff_utc":"2026-12-20T15:00:00Z",
                       "home_team":"Barcelona","away_team":"Valencia","league_id":"la_liga","season_id":"2026/27",
                       "home_team_id":"la_liga:barcelona","away_team_id":"la_liga:valencia",
                       "canonical_match_id":canonical_match_id("la_liga","2026/27","2026-12-20T15:00:00Z","la_liga:barcelona","la_liga:valencia"),
                       "match_status":"SCHEDULED","primary_source":"open-matchday","primary_snapshot_sha256":sha,
                       "primary_retrieved_at_utc":"2026-12-13T10:00:00Z"}
            self._write_csv(fixture_path,list(fixture),[fixture])
            self._write_csv(observation_path,
                ["match_key","source","field","value","observed_at_utc","evidence_status","source_event_id","source_url","snapshot_sha256"],[])
            initialize_database(database)
            import_normalized(fixture_path,observation_path,database,now="2026-12-13T11:00:00Z")
            import_normalized(fixture_path,observation_path,database,now="2026-12-13T11:00:00Z")
            with sqlite3.connect(database) as conn:
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM matches").fetchone()[0],1)
                self.assertEqual(conn.execute("SELECT COUNT(*) FROM teams").fetchone()[0],2)


if __name__ == "__main__":
    unittest.main()
