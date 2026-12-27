import unittest
from scripts.probe_openligadb_team_aliases import parse_team_list

class OpenLigaDBTeamAliasProbeTests(unittest.TestCase):
    def test_exact_provider_ids_and_names_are_extracted(self):
        rows=parse_team_list([
            {"teamId":40,"teamName":"FC Bayern München","teamIconUrl":"https://example.invalid/a.png"},
            {"teamId":6,"teamName":"Borussia Dortmund","teamIconUrl":"https://example.invalid/b.png"},
        ])
        self.assertEqual(rows,[
            {"source_team_id":"6","source_team_name":"Borussia Dortmund"},
            {"source_team_id":"40","source_team_name":"FC Bayern München"},
        ])

    def test_duplicate_provider_team_ids_fail_closed(self):
        with self.assertRaisesRegex(ValueError,"DUPLICATE_TEAM_ID"):
            parse_team_list([{"teamId":1,"teamName":"Team A"},{"teamId":1,"teamName":"Team B"}])

    def test_duplicate_provider_names_fail_closed(self):
        with self.assertRaisesRegex(ValueError,"DUPLICATE_TEAM_NAME"):
            parse_team_list([{"teamId":1,"teamName":"Team A"},{"teamId":2,"teamName":"team a"}])

    def test_missing_identity_fields_fail_closed(self):
        with self.assertRaisesRegex(ValueError,"TEAM_ID_MISSING"):
            parse_team_list([{"teamName":"Team A"}])
        with self.assertRaisesRegex(ValueError,"TEAM_NAME_MISSING"):
            parse_team_list([{"teamId":1}])
