import unittest
from collect_espn_injuries import (
    parse_injury_groups, parse_team_injury_payload, build_observations,
    collect_team_injuries,
)

class ESPNInjuryTests(unittest.TestCase):
    def test_parses_explicit_player_injury_records(self):
        payload={"injuries":[{"team":{"id":"359","displayName":"Arsenal"},"injuries":[
            {"athlete":{"id":"10","displayName":"Player A"},"status":"Out",
             "type":{"name":"Hamstring"},"detail":"Muscle injury","date":"2026-12-10"}
        ]}]}
        teams,status=parse_injury_groups(payload)
        self.assertEqual(status,"PARSED")
        self.assertEqual(teams["359"][0]["status"],"Out")
        self.assertEqual(teams["359"][0]["type"],"Hamstring")

    def test_parses_espn_league_injury_groups_by_numeric_team_id(self):
        payload={"injuries":[{"id":"359","displayName":"Arsenal","injuries":[
            {"athlete":{"id":"10","displayName":"Player A"},"status":"Out",
             "type":{"name":"Hamstring"}}
        ]}]}
        teams,status=parse_injury_groups(payload)
        self.assertEqual(status,"PARSED")
        self.assertEqual(teams["359"][0]["athlete_name"],"Player A")

    def test_parses_team_scoped_injury_array(self):
        payload={"team":{"id":"359"},"injuries":[
            {"athlete":{"id":"10","displayName":"Player A"},"status":"Out",
             "type":{"name":"Hamstring"}}
        ]}
        records,status=parse_team_injury_payload(payload,"359")
        self.assertEqual(status,"PARSED")
        self.assertEqual(len(records),1)
        self.assertEqual(records[0]["athlete_id"],"10")

    def test_parses_team_scoped_items_variant(self):
        payload={"items":[{"athlete":{"id":"11","displayName":"Player B"},
                           "status":"Questionable","type":{"description":"Ankle"}}]}
        records,status=parse_team_injury_payload(payload,"359")
        self.assertEqual(status,"PARSED")
        self.assertEqual(records[0]["type"],"Ankle")

    def test_empty_team_feed_is_unknown_not_fully_fit(self):
        records,status=parse_team_injury_payload({"injuries":[]},"359")
        self.assertEqual(status,"PARSED")
        self.assertEqual(records,[])
        fixtures=[{"match_key":"k","league":"Premier League","espn_event_id":"e"}]
        scoreboard={"events":[{"event_id":"e","teams":[
            {"home_away":"home","team_id":"359"},{"home_away":"away","team_id":"349"}]}]}
        payloads={"Premier League":{"teams":{"359":[],"349":[]},"team_hashes":{},"team_urls":{}}}
        self.assertEqual(build_observations(fixtures,scoreboard,payloads,"2026-12-13T00:00:00Z"),[])

    def test_emits_only_fixture_linked_positive_injuries(self):
        fixtures=[{"match_key":"k","league":"Premier League","espn_event_id":"e"}]
        scoreboard={"events":[{"event_id":"e","teams":[
            {"home_away":"home","team_id":"359"},{"home_away":"away","team_id":"349"}]}]}
        payloads={"Premier League":{"teams":{"359":[{"athlete_id":"10","athlete_name":"Player A","status":"Out"}],"349":[]},
                    "team_urls":{"359":"https://example.test/359/injuries"},
                    "team_hashes":{"359":"a"*64,"349":"b"*64}}}
        rows=build_observations(fixtures,scoreboard,payloads,"2026-12-13T00:00:00Z")
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["evidence_status"],"EXPLICIT_INJURY_REPORT")
        self.assertIn('"status":"Out"',rows[0]["value"])
        self.assertEqual(len(rows[0]["snapshot_sha256"]),64)

    def test_unknown_schema_is_not_empty(self):
        records,status=parse_team_injury_payload({"status":"ok"},"359")
        self.assertIsNone(records)
        self.assertEqual(status,"SCHEMA_UNKNOWN")

if __name__=="__main__":
    unittest.main()
