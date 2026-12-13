import unittest
from collect_espn_injuries import parse_injury_groups, build_observations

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

    def test_empty_feed_is_parsed_but_not_claimed_as_fully_fit(self):
        teams,status=parse_injury_groups({"injuries":[]})
        self.assertEqual(status,"PARSED")
        self.assertEqual(teams,{})
        fixtures=[{"match_key":"k","league":"Premier League","espn_event_id":"e"}]
        scoreboard={"events":[{"event_id":"e","teams":[
            {"home_away":"home","team_id":"359"},{"home_away":"away","team_id":"349"}]}]}
        payloads={"Premier League":{"teams":teams,"url":"u","sha256":"h"}}
        self.assertEqual(build_observations(fixtures,scoreboard,payloads,"2026-12-13T00:00:00Z"),[])

    def test_emits_only_fixture_linked_positive_injuries(self):
        fixtures=[{"match_key":"k","league":"Premier League","espn_event_id":"e"}]
        scoreboard={"events":[{"event_id":"e","teams":[
            {"home_away":"home","team_id":"359"},{"home_away":"away","team_id":"349"}]}]}
        payloads={"Premier League":{"teams":{"359":[{"athlete_id":"10","athlete_name":"Player A","status":"Out"}],"349":[]},"url":"u","sha256":"h"}}
        rows=build_observations(fixtures,scoreboard,payloads,"2026-12-13T00:00:00Z")
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]["evidence_status"],"EXPLICIT_INJURY_REPORT")
        self.assertIn('"status":"Out"',rows[0]["value"])

if __name__=="__main__":
    unittest.main()
