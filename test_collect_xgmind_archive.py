import csv
import json
import tempfile
import unittest
from pathlib import Path
from datetime import datetime, timezone

from collect_xgmind_archive import parse_archive, build_team_priors, build_alias_index, write_csv


def csv_payload(rows):
    header = (
        "match_id,match_date,season_year,league_code,league,country,round,"
        "home_team,away_team,home_score,away_score,half_home_score,half_away_score,"
        "xg_home,xg_away,shots_total_home,shots_total_away,shots_on_target_home,"
        "shots_on_target_away,corners_home,corners_away,possession_home,possession_away,"
        "total_goals,result,data_provider"
    )
    return (header + "\n" + "\n".join(rows) + "\n").encode()


class XGMindArchiveTests(unittest.TestCase):
    def setUp(self):
        self.retrieved = datetime(2026, 12, 13, 12, 0, tzinfo=timezone.utc)
        self.rows = [
            "QXC-A,2026-11-01,2026,EPL,Premier League,England,1,Alpha FC,Gamma FC,1,0,1,0,1.2,0.4,10,6,4,2,5,2,55,45,1,H,https://xgmind.com",
            "QXC-B,2026-11-03,2026,EPL,Premier League,England,2,Gamma FC,Beta FC,0,1,0,0,0.5,1.1,7,9,2,4,3,5,48,52,1,A,https://xgmind.com",
            "QXC-C,2026-11-05,2026,EPL,Premier League,England,3,Beta FC,Delta FC,2,0,1,0,1.6,0.3,12,4,5,1,7,1,61,39,2,H,https://xgmind.com",
            "QXC-D,2026-11-13,2026,EPL,Premier League,England,4,Delta FC,Alpha FC,0,2,0,1,0.2,1.4,5,11,1,5,2,6,40,60,2,A,https://xgmind.com",
            "QXC-E,2026-11-13,2026,MLS,Major League Soccer,USA,4,Other A,Other B,0,0,0,0,0.4,0.6,5,5,2,2,2,2,50,50,0,D,https://xgmind.com",
        ]
        self.registry = {"schema":"team-alias-registry-v1","aliases":{
            "Premier League":{"ESPN":{
                "Alpha FC":"alpha","Beta FC":"beta","Gamma FC":"gamma","Delta FC":"delta"
            }}
        }}

    def test_filters_exact_five_league_country_pair_and_preserves_provenance(self):
        rows, manifest = parse_archive(csv_payload(self.rows), self.retrieved)
        self.assertEqual(len(rows), 4)
        self.assertEqual(manifest["valid_xg_rows"], 4)
        self.assertEqual(manifest["latest_match_date"], "2026-11-13")
        self.assertEqual(manifest["latest_match_age_days"], 30)
        self.assertEqual(manifest["lag_policy_status"], "EXPECTED_30_DAY_LAG")
        self.assertEqual(rows[0]["license"], "CC BY 4.0")
        self.assertEqual(len(manifest["source_sha256"]), 64)

    def test_missing_xg_remains_missing_and_is_not_zero(self):
        altered = self.rows.copy()
        altered[0] = altered[0].replace(",1.2,0.4,", ",,0.4,")
        rows, manifest = parse_archive(csv_payload(altered), self.retrieved)
        self.assertEqual(rows[0]["xg_home"], "")
        self.assertEqual(rows[0]["xg_away"], "0.400000")
        self.assertEqual(rows[0]["xg_status"], "MISSING")
        self.assertEqual(manifest["missing_xg_rows"], 1)

    def test_duplicate_source_match_id_is_rejected(self):
        altered = self.rows + [self.rows[0].replace("QXC-A,", "QXC-A,")]
        with self.assertRaisesRegex(ValueError, "duplicate XG Mind match_id"):
            parse_archive(csv_payload(altered), self.retrieved)

    def test_future_match_date_is_rejected(self):
        altered = self.rows.copy()
        altered[0] = altered[0].replace("2026-11-01", "2026-12-14")
        with self.assertRaisesRegex(ValueError, "future match date"):
            parse_archive(csv_payload(altered), self.retrieved)

    def test_negative_xg_is_rejected(self):
        altered = self.rows.copy()
        altered[0] = altered[0].replace(",1.2,0.4,", ",-1.2,0.4,")
        with self.assertRaisesRegex(ValueError, "non-negative finite"):
            parse_archive(csv_payload(altered), self.retrieved)

    def test_priors_are_point_in_time_and_use_only_exact_aliases(self):
        rows, manifest = parse_archive(csv_payload(self.rows), self.retrieved)
        fixtures = [{
            "match_key":"fixture-1","canonical_match_id":"match_1","league":"Premier League",
            "kickoff_utc":"2026-12-14T18:00:00Z",
            "home_team_id":"premier_league:alpha","away_team_id":"premier_league:beta"
        }]
        features, unmatched = build_team_priors(rows, manifest, fixtures, self.registry)
        self.assertEqual(unmatched, 0)
        self.assertEqual(features[0]["eligibility"], "ELIGIBLE_LAGGED_XG")
        self.assertEqual(features[0]["home_prior_valid_matches"], 2)
        self.assertEqual(features[0]["away_prior_valid_matches"], 2)
        self.assertEqual(features[0]["home_latest_xg_match_date"], "2026-11-13")
        self.assertEqual(features[0]["home_prior_xg_for_avg10"], "1.300000")

    def test_same_day_data_is_excluded_and_stale_team_history_is_held(self):
        rows, manifest = parse_archive(csv_payload(self.rows), self.retrieved)
        fixtures = [{
            "match_key":"fixture-2","league":"Premier League",
            "kickoff_utc":"2027-01-10T18:00:00Z",
            "home_team_id":"premier_league:alpha","away_team_id":"premier_league:beta"
        }]
        features, _ = build_team_priors(rows, manifest, fixtures, self.registry)
        self.assertEqual(features[0]["eligibility"], "INSUFFICIENT_OR_STALE_XG")
        self.assertEqual(features[0]["home_prior_xg_for_avg10"], "")

    def test_snapshot_after_kickoff_is_held(self):
        rows, manifest = parse_archive(csv_payload(self.rows), self.retrieved)
        fixtures = [{
            "match_key":"fixture-3","league":"Premier League",
            "kickoff_utc":"2026-12-13T11:00:00Z",
            "home_team_id":"premier_league:alpha","away_team_id":"premier_league:beta"
        }]
        features, _ = build_team_priors(rows, manifest, fixtures, self.registry)
        self.assertEqual(features[0]["eligibility"], "SNAPSHOT_NOT_PRE_KICKOFF")

    def test_current_five_league_team_aliases_resolve_exactly(self):
        from pathlib import Path
        registry = json.loads((Path(__file__).parent / "team_alias_registry_v64.json").read_text(encoding="utf-8"))
        current_teams = {
            "Premier League": ["Arsenal","Aston Villa","Bournemouth","Brentford","Brighton","Chelsea","Coventry","Crystal Palace","Everton","Fulham","Hull City","Ipswich","Leeds","Liverpool","Manchester City","Manchester United","Newcastle","Nottingham Forest","Sunderland","Tottenham"],
            "La Liga": ["Alaves","Athletic Club","Atletico Madrid","Barcelona","Celta Vigo","Deportivo La Coruna","Elche","Espanyol","Getafe","Levante","Malaga","Osasuna","Racing Santander","Rayo Vallecano","Real Betis","Real Madrid","Real Sociedad","Sevilla","Valencia","Villarreal"],
            "Bundesliga": ["1. FC Köln","1899 Hoffenheim","Bayer Leverkusen","Bayern München","Borussia Dortmund","Borussia Mönchengladbach","Eintracht Frankfurt","FC Augsburg","FC Schalke 04","FSV Mainz 05","Hamburger SV","RB Leipzig","SC Freiburg","SC Paderborn 07","SV Elversberg","Union Berlin","VfB Stuttgart","Werder Bremen"],
            "Serie A": ["AC Milan","AS Roma","Atalanta","Bologna","Cagliari","Como","Fiorentina","Frosinone","Genoa","Inter","Juventus","Lazio","Lecce","Monza","Napoli","Parma","Sassuolo","Torino","Udinese","Venezia"],
            "Ligue 1": ["Angers","Auxerre","Estac Troyes","Le Havre","Le Mans","Lens","Lille","Lorient","Lyon","Marseille","Monaco","Nice","Paris FC","Paris Saint Germain","Rennes","Stade Brestois 29","Strasbourg","Toulouse"],
        }
        for league, names in current_teams.items():
            aliases = build_alias_index(registry, league)
            unresolved = [name for name in names if not aliases.get(__import__("collect_xgmind_archive").norm(name))]
            self.assertEqual(unresolved, [], f"{league} unresolved XG Mind aliases")

    def test_csv_export_keeps_feature_columns_when_first_fixture_is_ineligible(self):
        rows = [
            {"fixture_id": "already_played", "eligibility": "SNAPSHOT_NOT_PRE_KICKOFF"},
            {"fixture_id": "upcoming", "eligibility": "ELIGIBLE_LAGGED_XG",
             "home_prior_xg_for_avg10": "1.250000", "away_prior_xg_against_avg10": "1.100000"},
        ]
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "prior_features.csv"
            write_csv(path, rows)
            with path.open(encoding="utf-8", newline="") as handle:
                exported = list(csv.DictReader(handle))
            self.assertIn("home_prior_xg_for_avg10", exported[0])
            self.assertEqual(exported[1]["home_prior_xg_for_avg10"], "1.250000")
            self.assertEqual(exported[1]["away_prior_xg_against_avg10"], "1.100000")
            self.assertEqual(exported[0]["home_prior_xg_for_avg10"], "")

    def test_unexpected_archive_lag_is_held_for_policy_review(self):
        rows, manifest = parse_archive(csv_payload(self.rows), self.retrieved)
        altered_manifest = dict(manifest)
        altered_manifest["lag_policy_status"] = "LAG_POLICY_REVIEW"
        fixtures = [{
            "match_key":"fixture-4","league":"Premier League",
            "kickoff_utc":"2026-12-14T18:00:00Z",
            "home_team_id":"premier_league:alpha","away_team_id":"premier_league:beta"
        }]
        features, _ = build_team_priors(rows, altered_manifest, fixtures, self.registry)
        self.assertEqual(features[0]["eligibility"], "LAG_POLICY_REVIEW")


if __name__ == "__main__":
    unittest.main()
